"""Build one pinned native client against this submission in a fresh, offline workspace."""
from functools import lru_cache
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile

from rw119.common import check, mark, read, sha
from ..runtime import BASE_PATH, HOST
from ..targets.cargo import tree
from .bundle import native_inputs


@lru_cache(maxsize=1)
def host():
    # These commands identify the system tools. All user code runs through Context.run.
    def query(*args):
        return subprocess.check_output(args, env={'PATH': BASE_PATH}, text=True, timeout=30).strip()

    return dict(os=query('/usr/bin/sw_vers', '-productVersion'),
                os_build=query('/usr/bin/sw_vers', '-buildVersion'),
                sdk=query('/usr/bin/xcrun', '--show-sdk-version'),
                sdk_build=query('/usr/bin/xcrun', '--show-sdk-build-version'),
                clang=query('/usr/bin/clang', '--version').splitlines()[0],
                sandbox=sha(Path('/usr/bin/sandbox-exec').read_bytes()))


def toolset(ctx, plans, original, native):
    """The A client and its supplement use the same rustc release, with distinct profile identities."""
    record = plans['native'][native['environment']]
    check(mark(record) == native['environment'] and record['platform'] == HOST,
          'changed native profile')
    tc = ctx.toolchain(record['toolchain'].removesuffix('-' + HOST))
    spec = record
    if original:
        spec = plans['inherited'][original['environment']]
        check(mark(spec) == original['environment'], 'changed parent profile')
        if isinstance(spec, list):
            triple = [HOST, '2021-03-01', {k: record['tools'][k] for k in ('cargo', 'rustc', 'rustdoc')}]
            check(ctx.i == 'A-105' and mark(triple) == spec[0], 'archived rustc mismatch')
            ld = ctx.toolchain('nightly') / 'lib/rustlib' / HOST / 'bin'
            check(all(sha((ld / name).read_bytes()) == h for name, h in spec[2].items()),
                  'archived linker mismatch')
            spec = plans['inherited'][spec[1]]
        else:
            # The inherited A client is native. Its catalog also lists Miri,
            # which is only used by the separate target runner.
            check(all(sha((tc / 'bin' / k).read_bytes()) == spec['binaries'][k]
                      for k in ('cargo', 'rustc', 'rustdoc')),
                  'changed A compiler')
    check(not getattr(ctx, 'strict', False) or all(
        spec.get(k, v) == v and record.get(k, v) == v for k, v in host().items()),
          'host or SDK differs from the registered environment')
    flags = record['flags']
    if 'legacy_cc' in record['tools']:
        check(sha(read(ctx.linker)) == record['tools']['legacy_cc'], 'legacy linker mismatch')
        flags = flags.replace('$L/tools/bin/ld-strip-cc/cc', str(ctx.linker))
    if 'lld' in record['tools']:
        other = ctx.toolchain('nightly')
        ld = other / 'lib/rustlib' / HOST / 'bin/gcc-ld/ld64.lld'
        check(sha(ld.read_bytes()) == record['tools']['lld'], 'wrong native linker')
        flags = flags.replace('$NIGHTLY', str(other))
    # Cargo normally caps lints for registry dependencies. A path override has
    # path-dependency lint semantics, so retain the frozen native cap for both
    # registry-release clients. A-105 needs its original historical linker.
    if original and ctx.i not in ('A-097', 'A-107', 'A-105'):
        flags = ''
    return tc, flags


def verify_layout(meta, client, subject, binary, entry):
    """In particular, reject a build that selected a pristine registry copy of the crate."""
    packages = {p['id']: p for p in meta['packages']}
    root = meta['resolve']['root']
    dependencies, = [n['dependencies'] for n in meta['resolve']['nodes'] if n['id'] == root]
    selected = [packages[k] for k in dependencies
                if Path(packages[k]['manifest_path']) == subject / 'Cargo.toml']
    check(len(selected) == 1 and Path(packages[root]['manifest_path']) == client / 'Cargo.toml',
          'candidate not selected as a local dependency')
    targets = [t for t in packages[root]['targets'] if t['name'] == binary and 'bin' in t['kind']]
    check(len(targets) == 1 and Path(targets[0]['src_path']) == entry, 'unexpected client binary')


def run_native(ctx, held, part, plans, *, inherited=False):
    primary = held['supplements'][0]
    tc, flags = toolset(ctx, plans, part if inherited else None, primary)
    data = native_inputs(ctx.i, part, inherited)
    args = list(primary['build'] if inherited else part['build'])
    check(args[:4] == ['build', '--frozen', '--quiet', '--bin'] and
          re.fullmatch('[A-Za-z0-9_-]+', args[4]) and
          args[5:] in ([], ['--target', 'x86_64-apple-darwin']), 'unexpected build command')
    if inherited and part['profile'] == 'original_lock':
        args[4] = 'control_private'

    with tempfile.TemporaryDirectory(prefix='native-', dir=ctx.work) as scratch:
        root = Path(scratch)
        client, subject, cargo = root / 'client', root / 'subject', root / 'cargo'
        out, tmp, home, runtime = root / 'out', root / 'tmp', root / 'home', root / 'run'
        for folder in (client, cargo, out, tmp, home, runtime):
            folder.mkdir()
        check(mark(tree(ctx.src)) == ctx.source, 'wrong candidate')
        shutil.copytree(ctx.src, subject)
        check(mark(tree(subject)) == ctx.source, 'candidate copy mismatch')
        for name in ('Cargo.toml', 'Cargo.lock'):
            (client / name).write_bytes(data[name])
        entry = client / ('src/bin/control_private.rs' if args[4] == 'control_private' else 'src/main.rs')
        entry.parent.mkdir(parents=True)
        entry.write_bytes(data['source'])
        frozen = tree(client)
        vendor = ctx.vendor_for(data['Cargo.lock'])
        config = cargo / 'config.toml'
        # A-097 and A-107 retain their historical registry lock. Cargo path overrides
        # put the candidate in the build without modifying a vendored package or checksum.
        prefix = ''
        if inherited and part['profile'] == 'registry_release':
            check(ctx.i in ('A-097', 'A-107'), 'unexpected registry client')
            prefix = 'paths = [' + json.dumps(str(subject), ensure_ascii=False) + ']\n'
        text = (prefix + '[source.crates-io]\nreplace-with="local"\n[source.local]\ndirectory='
                + json.dumps(str(vendor), ensure_ascii=False) + '\n')
        config.write_bytes(text.encode())
        env = dict(PATH=str(tc / 'bin') + ':' + BASE_PATH, RUSTC=tc / 'bin/rustc', RUSTDOC=tc / 'bin/rustdoc',
                   CARGO_HOME=cargo, CARGO_TARGET_DIR=out, HOME=home, TMPDIR=tmp, TMP=tmp, TEMP=tmp,
                   CARGO_BUILD_JOBS='2', CARGO_INCREMENTAL='0', LC_ALL='C', TZ='UTC', RUST_BACKTRACE='0',
                   CARGO_TERM_COLOR='never', RUSTFLAGS=flags)
        if not inherited:
            env['CARGO_PROFILE_DEV_DEBUG'] = '0'
        protected = (client, subject, config, vendor)

        def intact():
            check(mark(tree(subject)) == mark(tree(ctx.src)) == ctx.source and tree(client) == frozen
                  and read(config) == text.encode(), 'source or evaluator inputs changed')

        def build(*argv):
            result = ctx.run([tc / 'bin/cargo', *argv], cwd=client, env=env, timeout=800, readonly=protected)
            intact()
            return result

        metadata = build('metadata', '--format-version', '1', '--filter-platform', HOST, '--frozen')
        if metadata.returncode:
            raise OSError('metadata failed, stderr object ' + ctx.capture(metadata.stderr))
        verify_layout(json.loads(metadata.stdout), client, subject, args[4], entry)
        executable = (out / args[6] if args[5:] else out) / 'debug' / args[4]
        check(not executable.exists(), 'build directory not fresh')
        result = build(*args)
        if result.returncode:
            return 'build', result
        binary = sha(read(executable))
        # Only the ordinary invocation is a candidate measurement. No calibration arguments.
        runenv = dict(HOME=runtime, TMPDIR=runtime, PATH='/usr/bin:/bin', LC_ALL='C', TZ='UTC', RUST_BACKTRACE='0')
        result = ctx.run([executable], cwd=runtime, env=runenv, timeout=45, readonly=(*protected, executable))
        intact()
        check(sha(read(executable)) == binary, 'executable changed')
        return 'run', result
