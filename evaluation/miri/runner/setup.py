"""Build an independent local evaluator from verified upstream archives and a pinned patch."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolchain as tc
from common import ROOT, check, packed, read, sha

ARCHIVES = {
    'rust.tar.gz': ('https://codeload.github.com/rust-lang/rust/tar.gz/' + tc.SOURCE,
                    '543e162fcb1afe3aabd5b22cd83aac2d79cb596c7564fb710f7c7b99d522cd33'),
    'dev.tar.xz': ('https://static.rust-lang.org/dist/2026-03-02/rustc-dev-nightly-' + tc.HOST + '.tar.xz',
                   '0b3b619ed4d4c9886c21d33faa3994451d4fde787bc55bb4bd72e09816e32b9e')
}


def setup():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--runtime', type=Path, required=True, help='a new directory outside the checkout')
    ap.add_argument('--archives', type=Path, help='existing directory with rust.tar.gz and dev.tar.xz')
    ap.add_argument('--offline', action='store_true', help='use installed Rust and local archives and Cargo cache')
    args = ap.parse_args()
    rt = args.runtime.resolve()
    check(rt != ROOT and ROOT not in rt.parents and not rt.exists() and not args.runtime.is_symlink(),
          'runtime must be new and outside the checkout')
    os.umask(0o077)
    rt.mkdir()
    env = {k: os.environ[k] for k in ('HOME', 'PATH', 'TMPDIR', 'CARGO_HOME', 'RUSTUP_HOME') if k in os.environ}
    def call(*cmd, cwd=rt, **extra):
        subprocess.run([str(x) for x in cmd], cwd=cwd, env=dict(env, **extra), check=True)

    if args.offline:
        check(args.archives is not None, 'offline setup requires --archives')
        env['CARGO_NET_OFFLINE'] = 'true'
    else:
        call(tc.host(), 'toolchain', 'install', tc.TC, '--profile', 'minimal', '--component', 'miri,rust-src')
    official = tc.toolchain()
    for fname, (url, checksum) in ARCHIVES.items():
        archive = (args.archives or rt).resolve() / fname
        if not args.archives:
            call('curl', '--fail', '--show-error', '--location', '--retry', '2', '--output', archive, url)
        check(sha(read(archive)) == checksum, 'unexpected archive bytes: ' + fname)
        if fname == 'rust.tar.gz':
            prefix = 'rust-' + tc.SOURCE + '/src/tools/miri'
            call('tar', '-xzf', archive, prefix)
            (rt / prefix).rename(rt / 'observer')
        else:
            call('tar', '-xJf', archive)
    observer = rt / 'observer'
    call('patch', '-p1', '-i', tc.BASE / 'observer/observer.patch', cwd=observer)
    spans = rt / 'spans'
    for name in tc.SPAN_CODE:
        path = spans / name
        path.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(tc.BASE / 'spans' / name, path)
    tc.source_checks(rt)

    # Build against a local copy. Never modify the user's installed toolchain.
    compiler = rt / 'tc'
    shutil.copytree(official, compiler)
    dev = rt / ('rustc-dev-nightly-' + tc.HOST) / 'rustc-dev/lib'
    shutil.copytree(dev, compiler / 'lib', dirs_exist_ok=True)
    flags = ['-C', 'link-arg=-Wl,-rpath,@executable_path/../lib', '-L', str(compiler / 'lib'), '-Zunstable-options']
    call(compiler / 'bin/cargo', 'build', '--bin', 'miri', '--locked', '--no-default-features',
         '--features', 'stack-cache,tracing', cwd=observer,
         RUSTC=str(compiler / 'bin/rustc'), RUSTDOC=str(compiler / 'bin/rustdoc'),
         CARGO_ENCODED_RUSTFLAGS='\x1f'.join(flags), DYLD_LIBRARY_PATH=str(compiler / 'lib'),
         CARGO_BUILD_JOBS='4', CARGO_PROFILE_DEV_DEBUG='0', CARGO_PROFILE_DEV_OPT_LEVEL='1')
    shutil.copy(observer / 'target/debug/miri', compiler / 'bin/miri-observe')
    cargo = [tc.RUSTUP, 'run', tc.TC, 'cargo']
    call(*cargo, 'build', '--release', '--locked', cwd=spans)
    for target in tc.ENV['sysroots']:
        call(*cargo, 'miri', 'setup', '--target', target, MIRI_SYSROOT=str(rt / 'sysroot'))
    seal = tc.inspect(rt)
    with (rt / 'runtime.json').open('xb') as f:
        f.write(packed(seal))
    print(packed(tc.doctor(rt)).decode())


if __name__ == '__main__':
    setup()
