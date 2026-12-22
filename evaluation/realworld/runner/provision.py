"""Provision only published toolchains and content-addressed dependencies outside the clone."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from rw119.common import check, load, mark, packed, read, sha
from .dependencies import collect, obtain, vendor_for
from .runtime import HOST, HERE, BASE_PATH, DEFAULT, LEGACY, LINKER, sdk, sysroot, toolchain

XARGO = ('xargo', '0.3.23')
XARGO_HASH = 'fdb7401f5393b49011abb293b4218c63dd69f9a4c4d8bc02a5e9d6a21d6a358e'
CROSS = 'x86_64-apple-darwin'


def packages():
    blobs = collect([*HERE.glob('*.lock'), *HERE.rglob('Cargo.lock')])
    blobs[XARGO] = XARGO_HASH
    return blobs


def command(args, cwd, env):
    subprocess.run(list(map(str, args)), cwd=cwd, env=env, check=True, stdout=sys.stderr, timeout=2400)


def build_env(runtime, work, tag, lock):
    tc = toolchain(tag)
    lib = vendor_for(runtime / 'vendor', work, read(lock))
    for d in ['cargo', 'home', 'tmp']:
        (work / d).mkdir(exist_ok=True)
    config = ('[source.crates-io]\nreplace-with = "pinned"\n[source.pinned]\ndirectory = ' +
              json.dumps(str(lib)) + '\n')
    (work / 'cargo/config').write_text(config)
    env = dict(HOME=str(work/'home'), TMPDIR=str(work/'tmp'), CARGO_HOME=str(work/'cargo'),
               CARGO_NET_OFFLINE='true', PATH=str(tc/'bin')+':'+BASE_PATH, SDKROOT=sdk(),
               RUSTUP_HOME=os.environ.get('RUSTUP_HOME', str(Path.home()/'.rustup')), RUSTUP_TOOLCHAIN=tc.name,
               CARGO_BUILD_JOBS='3', CARGO_TERM_COLOR='never')
    return tc, env


def build_xargo(runtime):
    dest = runtime / 'xargo/bin'
    if all((dest / x).is_file() for x in ('xargo','xargo-check')):
        return
    with tempfile.TemporaryDirectory(dir=runtime) as scratch:
        work = Path(scratch)
        tc, env = build_env(runtime, work, 'nightly-2021-09-01', HERE/'xargo.lock')
        source = runtime / 'vendor/xargo-0.3.23'
        check(read(source/'Cargo.lock') == read(HERE/'xargo.lock'), 'wrong xargo lock')
        shutil.copytree(source, work/'src')
        command([tc/'bin/cargo','build','--release','--frozen'], work/'src', env)
        dest.mkdir(parents=True, exist_ok=True)
        for name in ['xargo', 'xargo-check']:
            shutil.copy2(work/'src/target/release'/name, dest/name)


def build_legacy(runtime, tag):
    dest = runtime / 'sysroots' / tag
    if dest.exists():
        sysroot(runtime, tag)
        return
    with tempfile.TemporaryDirectory(dir=runtime) as scratch:
        work = Path(scratch)
        tc, env = build_env(runtime, work, tag, HERE/(tag+'.lock'))
        xargo = runtime/'xargo/bin'
        paths = [tc/'bin'] + ([LINKER.parent] if tag == 'nightly-2020-12-01' else []) + [xargo]
        env.update(PATH=':'.join(map(str, paths))+':'+BASE_PATH, XARGO_CHECK=str(xargo/'xargo-check'), RUSTFLAGS='')
        (work/'Cargo.toml').write_text('[package]\nname="sysroot-probe"\nversion="0.0.0"\nedition="2018"\n')
        (work/'src').mkdir()
        (work/'src/lib.rs').write_text('#[test] fn probe() { assert_eq!(2+2,4); }\n')
        command([tc/'bin/cargo','miri','test'], work, env)
        cache = Path('Library/Caches/org.rust-lang.miri')
        check((work/'home'/cache/'HOST/lib/rustlib'/HOST/'lib').is_dir(), 'missing old sysroot')
        dest.mkdir(parents=True)
        shutil.copytree(work/'home'/cache, dest/cache, ignore=shutil.ignore_patterns('target'))
    sysroot(runtime, tag)


def build_modern(runtime, arch):
    dest = runtime / 'sysroots' / DEFAULT / arch
    if dest.exists():
        sysroot(runtime, DEFAULT, arch)
        return
    with tempfile.TemporaryDirectory(dir=runtime) as scratch:
        work = Path(scratch)
        tc, env = build_env(runtime, work, DEFAULT, HERE/'std.lock')
        lib = tc / 'lib/rustlib/src/rust/library'
        check(read(lib/'Cargo.lock') == read(HERE/'std.lock'), 'wrong standard library source')
        env.update(MIRI_SYSROOT=str(work/'build'), RUST_SRC_PATH=str(lib))
        command([tc/'bin/cargo','miri','setup','--target',arch], work, env)
        dest.parent.mkdir(parents=True, exist_ok=True)
        (work/'build').rename(dest)
    sysroot(runtime, DEFAULT, arch)


def prepare_compilers(offline):
    sdk()
    for name, pins in load(HERE/'compilers.json').items():
        try:
            tc = toolchain(name)
        except OSError:
            if offline:
                raise
            if not shutil.which('rustup'):
                raise OSError('install rustup first')
            args = ['rustup', 'toolchain', 'install', name+'-'+HOST, '--profile', 'minimal']
            if 'miri' in pins:
                args.extend(['--component', 'miri,rust-src'])
            if name == DEFAULT:
                args.extend(['--target', CROSS])
            subprocess.run(args, check=True, stdout=sys.stderr)
            tc = toolchain(name)
        if 'miri' in pins and not (tc/'lib/rustlib/src/rust/library').is_dir():
            if offline:
                raise OSError('missing rust-src in ' + name)
            subprocess.run(['rustup','component','add','--toolchain',tc.name,'rust-src'],
                           check=True, stdout=sys.stderr)
        if name == DEFAULT and not (tc/'lib/rustlib'/CROSS/'lib').is_dir():
            if offline:
                raise OSError('missing target ' + CROSS)
            subprocess.run(['rustup','target','add','--toolchain',tc.name,CROSS],
                           check=True, stdout=sys.stderr)
    subprocess.run(['/usr/bin/arch','-x86_64','/usr/bin/true'], check=True)


def runtime_info(runtime):
    from .semantic.native import host
    from .dependencies import validate
    pins = load(HERE/'compilers.json')
    for tag in pins:
        toolchain(tag)
    tools = {}
    for k in ('xargo', 'xargo-check'):
        tools[k] = sha(read(runtime/'xargo/bin'/k))
    for tag, arch in [(x, HOST) for x in LEGACY] + [(DEFAULT, HOST), (DEFAULT, CROSS)]:
        path = sysroot(runtime, tag, arch)
        inventory = {p.relative_to(path).as_posix(): sha(read(p)) for p in path.rglob('*') if p.is_file()}
        check(any('libstd-' in f for f in inventory), 'incomplete sysroot ' + tag)
        tools[tag + '/' + arch] = mark(inventory)
    pkgs = packages()
    vendor = {}
    for (name, version), h in pkgs.items():
        p = runtime/'vendor'/(name+'-'+version)
        validate(p, h)
        vendor[p.name] = sha(read(p/'.cargo-checksum.json'))
    return dict(schema='miragent-rw-runtime/1', host=host(), toolchains=pins, support=tools,
                packages=len(pkgs), vendor=mark(vendor), linker=sha(read(LINKER)))


def doctor(runtime):
    stamp = load(runtime/'runtime.json')
    info = runtime_info(runtime)
    check(stamp == info, 'environment changed since setup')
    return info


def setup(runtime, offline, jobs):
    from rw119.common import ROOT
    check(runtime != ROOT and ROOT not in runtime.parents and runtime not in ROOT.parents,
          'choose a dedicated runtime outside the checkout')
    runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
    check(all(p.name in {'runtime.json','vendor','cache','sysroots','xargo'} and not p.is_symlink()
              for p in runtime.iterdir()), 'use an empty or previously provisioned runtime')
    prepare_compilers(offline)
    needed = packages()
    print('Checking', len(needed), 'pinned packages', file=sys.stderr, flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(lambda item: obtain(runtime, item, offline), needed.items()))
    build_xargo(runtime)
    for tag in LEGACY:
        build_legacy(runtime, tag)
    for arch in (HOST, CROSS):
        build_modern(runtime, arch)
    info = runtime_info(runtime)
    stamp = runtime/'runtime.json'
    if stamp.exists():
        check(load(stamp) == info, 'runtime changed, use a new directory')
    else:
        with stamp.open('xb') as out:
            out.write(packed(info))
    return info
