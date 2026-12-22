"""Shared candidate environment. Only the evaluator process can write result objects."""
from functools import lru_cache
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import tempfile

from rw119.common import ROOT, check, load, read, sha
from .dependencies import vendor_for

HERE = Path(__file__).resolve().parent
HOST = 'aarch64-apple-darwin'
DEFAULT = 'nightly-2025-12-23'
LEGACY = ('nightly-2020-12-01', 'nightly-2021-09-01')
LINKER = HERE / 'ld-strip-cc/cc'
BASE_PATH = '/usr/bin:/bin:/usr/sbin:/sbin'
STREAM_LIMIT = 128 * 1024**2


def canonical(name):
    name = name.removesuffix('-' + HOST)
    return DEFAULT if name == 'nightly' else name


@lru_cache(None)
def toolchain(name):
    """Accept an alias only when the actual tools match the recorded binaries."""
    tag = canonical(name)
    pins = load(HERE / 'compilers.json')
    check(tag in pins, 'unknown rust toolchain ' + tag)
    root = Path(os.environ.get('RUSTUP_HOME', Path.home() / '.rustup')) / 'toolchains'
    for variant in ([tag, 'nightly'] if tag == DEFAULT else [tag]):
        d = (root / (variant + '-' + HOST)).resolve()
        if all((d/'bin'/key).is_file() and sha((d/'bin'/key).read_bytes()) == digest
               for key, digest in pins[tag].items()):
            return d
    raise OSError('missing or mismatched toolchain ' + tag + ' (run setup)')


@lru_cache(None)
def sdk():
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        raise OSError('the pinned execution environment requires Apple Silicon macOS')
    return subprocess.check_output(['/usr/bin/xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()


def sysroot(runtime, name, target=HOST):
    tag = canonical(name)
    check(target in (HOST, 'x86_64-apple-darwin'), 'unexpected Miri target')
    if tag in LEGACY:
        path = runtime / 'sysroots' / tag / 'Library/Caches/org.rust-lang.miri/HOST'
    else:
        path = runtime / 'sysroots' / tag / target
    if not (path / 'lib/rustlib' / target / 'lib').is_dir():
        raise OSError('missing Miri sysroot for ' + tag + ' ' + target + ' (run setup)')
    return path


def capture(storage, data):
    check(isinstance(data, bytes) and len(data) <= STREAM_LIMIT, 'invalid stream')
    h = sha(data)
    if data:
        folder = storage / 'objects'
        folder.mkdir(mode=0o700, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
            f.write(data)
        os.replace(f.name, folder / h)
    return h


def policy(readable, writable, protected=()):
    def allowed(paths):
        return ''.join(' (subpath ' + json.dumps(str(Path(d).resolve()), ensure_ascii=False) + ')'
                       for d in sorted(set(map(str, paths))))
    return ('(version 1)(allow default)(deny network*)(deny file-write*)'
            '(allow file-write* (literal "/dev/null")' + allowed(writable) + ')'
            '(deny file-read-data (subpath "/Users") (subpath "/private") (subpath "/Volumes")'
            + allowed([Path.home(), ROOT]) + ')'
            '(allow file-read-data (subpath "/private/etc") (subpath "/private/var/db/timezone")'
            ' (subpath "/private/var/db/dyld") (subpath "/dev")'
            + allowed([*readable, *writable]) + ')'
            + ('(deny file-write*' + allowed(protected) + ')' if protected else ''))


class Context:
    """Create a fresh per-check execution context in a private scratch directory."""
    def __init__(self, i, src, work, source, storage, runtime, strict=False):
        self.i, self.source = i, source
        self.src, self.work, self.storage, self.runtime = (
            Path(p).resolve() for p in (src, work, storage, runtime))
        self.work.mkdir(exist_ok=True, parents=True)
        self.vendor = self.runtime / 'vendor'
        self.linker = LINKER
        self.xargo = self.runtime / 'xargo/bin'
        self._read = {self.src, self.vendor, self.linker.parent, self.xargo}
        self.strict = strict
        self.calls = []

    def toolchain(self, name):
        tc = toolchain(name)
        self._read.add(tc)
        return tc

    def sysroot(self, name, target=HOST):
        root = sysroot(self.runtime, name, target)
        self._read.add(root.parent if canonical(name) in LEGACY else root)
        return root

    def vendor_for(self, lock):
        return vendor_for(self.vendor, self.work, lock)

    def capture(self, data):
        return capture(self.storage, data)

    def run(self, args, *, cwd, env, timeout=300, readonly=()):
        """Run an explicit recipe without inheriting the evaluator's shell environment."""
        cwd = Path(cwd).resolve()
        check(self.work == cwd or self.work in cwd.parents, 'unexpected current directory')
        paths = [*self._read, *readonly, sdk()]
        environment = {k: str(v) for k, v in env.items()}
        environment.setdefault('PATH', BASE_PATH)
        environment.setdefault('SDKROOT', sdk())
        environment['CARGO_NET_OFFLINE'] = 'true'
        command = list(map(str, args))
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
            proc = subprocess.Popen(['/usr/bin/sandbox-exec', '-p', policy(paths, [self.work], readonly), *command],
                                    cwd=cwd, env=environment, start_new_session=True,
                                    stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            try:
                proc.wait(timeout=timeout)
            except BaseException as exc:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
                if isinstance(exc, subprocess.TimeoutExpired):
                    raise TimeoutError('evaluation process timed out') from exc
                raise
            if proc.returncode < 0:
                raise OSError('evaluation process terminated by signal ' + str(-proc.returncode))
            for stream in (out, err):
                if stream.tell() > STREAM_LIMIT:
                    raise OSError('evaluation stream too large')
                stream.seek(0)
            stdout, stderr = out.read(), err.read()
        if stderr.startswith(b'sandbox-exec:'):
            raise OSError('sandbox launch failed')
        self.calls.append(dict(program=Path(command[0]).name, code=proc.returncode,
                               stdout=sha(stdout), stderr=sha(stderr)))
        return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
