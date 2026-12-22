"""Offline Cargo execution shared by existing L test slots and ordinary checks."""
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from rw119.common import check, mark, parse, read, sha
from rw119.projection import safe_name
from runner.dependencies import locked

_ROOT = Path(__file__).resolve().parent
_ENVIRONMENTS = 'dbb6c21744ab2f1044bf5eed280113f4bd182aaf28a45fd5ff1a5c15a8aa0d02'
_TOOLCHAINS = {'registered': 'nightly', 'x86_64-apple': 'nightly',
               'n2020-12': 'nightly-2020-12-01', 'n2021-09': 'nightly-2021-09-01'}
_SYSTEM = '/usr/bin:/bin:/usr/sbin:/sbin'


def environments():
    raw = read(_ROOT / 'environments.json')
    check(sha(raw) == _ENVIRONMENTS, 'changed L environment specifications')
    return parse(raw)


def registered(profile, environment):
    name = profile.split('@', 1)[1] if '@' in profile else 'registered'
    check(name in _TOOLCHAINS, 'unrecognized L toolchain')
    record = environments()[name]
    check(mark(record) == environment, 'environment and profile disagree')
    return name, record


def _system(*args):
    return subprocess.check_output(args, env={'PATH': _SYSTEM}, text=True, timeout=30).strip()


@lru_cache(maxsize=4)
def _host(tc, name, strict):
    """Check only the trusted host tools here. Candidate processes always use Context.run."""
    spec = environments()[name]
    check(os.uname().sysname == 'Darwin' and os.uname().machine == 'arm64',
          'expected Apple Silicon macOS')
    if strict:
        check(_system('/usr/bin/sw_vers', '-productVersion') == spec['os'] and
              _system('/usr/bin/sw_vers', '-buildVersion') == spec['os_build'] and
              _system('/usr/bin/xcrun', '--show-sdk-version') == spec['sdk'] and
              _system('/usr/bin/xcrun', '--show-sdk-build-version') == spec['sdk_build'] and
              _system('/usr/bin/xcrun', 'clang', '--version').splitlines()[0] == spec['clang'],
              'registered L host or SDK unavailable')
    for tool, expected in spec['binaries'].items():
        check(sha((tc / 'bin' / tool).read_bytes()) == expected, 'L toolchain differs: ' + tool)
    if 'native_target' in spec:
        native = spec['native_target']
        lib = tc / 'lib/rustlib' / spec['target'] / 'lib'
        if strict:
            check({p.name: sha(p.read_bytes()) for p in lib.iterdir() if p.is_file()} == native['target_std']
                  and all(sha(Path(p).read_bytes()) == h for p, h in native['rosetta'].items())
                  and _system('/usr/bin/arch', '-x86_64', '/usr/bin/uname', '-m') == native['machine'],
                  'cross-target runtime unavailable')
        std = (tc / 'lib/rustlib/src/rust/library/Cargo.lock').read_bytes()
        check(sha(std) == spec['build_std']['sysroot_lock'] and
              locked(std) == {tuple(x['package']): x['digest'] for x in spec['build_std']['packages']},
              'cross-target standard library lock changed')
        return std
    return b''


@lru_cache(maxsize=2)
def _legacy(name, sysroot, xargo, linker, strict):
    spec = environments()[name]
    check(sysroot.name == 'HOST', 'missing legacy Miri sysroot')
    lib = sysroot / 'lib/rustlib' / spec['target'] / 'lib'
    check(all(any(f.is_file() and f.stat().st_size > 0 for f in lib.glob('lib' + c + '-*.rmeta'))
              for c in ('core', 'alloc', 'std', 'test')) and (xargo / 'xargo-check').is_file(),
          'legacy compiler support unavailable')
    if not strict:
        return
    for path, expected in spec['sysroot'].items():
        check(sha((sysroot.parent / path).read_bytes()) == expected, 'legacy sysroot differs')
    for tool, expected in spec['xargo'].items():
        check(sha((xargo / tool).read_bytes()) == expected, 'legacy xargo differs')
    if 'linker' in spec:
        check(sha(linker.read_bytes()) == spec['linker']['files']['cc'], 'legacy linker differs')


def tree(root):
    result = {}
    for p in root.rglob('*'):
        check(not p.is_symlink(), 'unexpected link in test project')
        if not p.is_dir():
            check(p.is_file(), 'special file in test project')
            result[p.relative_to(root).as_posix()] = sha(read(p))
    return result


def _execute(ctx, *, root, project, files, command, env, lock, std, timeout):
    """Keep the source tree and test files read-only and all build output outside both."""
    subject = root / 'subject'
    check(mark(tree(ctx.src)) == ctx.source, 'candidate source digest mismatch')
    shutil.copytree(ctx.src, subject)
    check(mark(tree(subject)) == ctx.source, 'staged candidate changed')
    for k, body in files.items():
        check(safe_name(k) and type(body) is bytes and
              (k.startswith('client/') or k == 'subject/Cargo.lock'), 'unexpected test file')
        path = root / k
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    vendor = ctx.vendor_for(lock + (b'\n' + std if std else b''))
    cargo = root / 'cargo'
    cargo.mkdir()
    config = ('[source.crates-io]\nreplace-with = "local"\n[source.local]\ndirectory = ' +
              json.dumps(str(vendor), ensure_ascii=False) + '\n')
    (cargo / 'config.toml').write_text(config, encoding='utf-8')
    for sub in ('home', 'tmp', 'build'):
        (root / sub).mkdir()
    env.update(CARGO_HOME=str(cargo), CARGO_TARGET_DIR=str(root / 'build'), CARGO_NET_OFFLINE='true',
               CARGO_TERM_COLOR='never', CARGO_INCREMENTAL='0', CARGO_BUILD_JOBS='2',
               HOME=str(root / 'home'), TMPDIR=str(root / 'tmp'))
    protected = [subject] + ([root / 'client'] if project == 'client' else [])
    snapshot = [tree(p) for p in protected]
    result = ctx.run(command, cwd=root / project, env=env, timeout=timeout,
                     readonly=(*protected, vendor, cargo / 'config.toml'))
    check(snapshot == [tree(p) for p in protected] and mark(tree(ctx.src)) == ctx.source,
          'source or test changed during measurement')
    check(0 <= result.returncode <= 255, 'missing process return code')
    # Keep the streams untouched. Missing tools, malformed transcripts, etc. remain
    # subject to the release scorer, never to a local success heuristic.
    ran = re.search(rb'(?im)^\s*Running\s+|cargo-miri runner|miri[_-]runner', result.stderr)
    refused = re.search(rb'(?m)^error(?:\[[^\]]+\])?:', result.stderr)
    stage = 'build' if result.returncode and refused and not ran else 'run'
    return stage, result


def run_l(ctx, *, profile, environment, lock, command, files, miriflags='', rustflags='', timeout=300):
    """The caller checks the slot recipe and inventory. Use the actual resolved lock bytes."""
    name, spec = registered(profile, environment)
    toolchain = _TOOLCHAINS[name]
    tc = ctx.toolchain(toolchain)
    strict = getattr(ctx, 'strict', False)
    std = _host(tc, name, strict)
    project = 'client' if 'client/Cargo.toml' in files else 'subject'
    files = dict(files)
    if project == 'client':
        files.setdefault('client/src/lib.rs', b'\n')
    raw = files.get(project + '/Cargo.lock')
    check(raw and sha(raw) == lock, 'L lock digest mismatch')
    miri = command[:2] == ['miri', 'test']
    check((miri or command[:1] == ['test']) and '--locked' in command and '--offline' in command
          and ('-native' not in profile) == miri, 'unexpected L invocation')
    tools = tc / 'bin'
    paths = [str(tools)]
    env = dict(RUSTFLAGS=rustflags, MIRIFLAGS=miriflags, RUSTDOC=str(tools / 'rustdoc'))
    if miri:
        sysroot = ctx.sysroot(toolchain, spec.get('target', spec['host']))
        if 'sysroot' in spec:
            linker = ctx.linker if 'linker' in spec else None
            _legacy(name, sysroot, ctx.xargo, linker, strict)
            if linker:
                paths.append(str(linker.parent))
            paths.append(str(ctx.xargo))
            env['XARGO_CHECK'] = str(ctx.xargo / 'xargo-check')
        env.update(MIRI=str(tools / 'miri'), MIRI_SYSROOT=str(sysroot))
    else:
        env['RUSTC'] = str(tools / 'rustc')
    env['PATH'] = ':'.join(paths + [_SYSTEM])
    with tempfile.TemporaryDirectory(prefix='test-', dir=ctx.work) as scratch:
        return _execute(ctx, root=Path(scratch), project=project, files=files,
                        command=[str(tools / 'cargo'), *command], env=env, lock=raw,
                        std=std, timeout=timeout)
