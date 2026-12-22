"""Host checks and measured, relocatable runtime identity."""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
PARENT = BASE.parent
sys.path.insert(0, str(PARENT))
from common import ROOT, check, load, mark, read, sha

ENV = load(PARENT / 'environment.json')
TC = ENV['toolchain']
RUSTUP = shutil.which('rustup')
SANDBOX = ['/usr/bin/sandbox-exec', '-p', '(version 1)(allow default)(deny network*)']
SOURCE = '80381278a08582356c13b0f52af92d27c567c230'
HOST = ENV['host']
SPAN_CODE = ('Cargo.lock', 'Cargo.toml', 'src/main.rs')


def host():
    check(sys.platform == 'darwin' and platform.machine() == 'arm64', 'requires Apple Silicon macOS')
    check(Path(SANDBOX[0]).is_file() and RUSTUP, 'install Rustup and check sandbox-exec')
    return RUSTUP


def toolchain():
    cmd = [host(), 'run', TC, 'rustc']
    tc = Path(subprocess.check_output(cmd + ['--print', 'sysroot'], text=True).strip()).resolve()
    check(subprocess.check_output(cmd + ['-vV'], text=True).strip() == ENV['rustc'].strip(),
          'unexpected compiler version')
    for name, expected in ENV['files'].items():
        check(sha(read(tc / name)) == expected, 'unexpected toolchain file ' + name)
    return tc


def source_checks(runtime):
    src = runtime / 'observer'
    locked = load(BASE / 'observer/sources.json')
    check(set(locked) == {p.relative_to(src).as_posix() for p in (src / 'src').rglob('*.rs')}
          | {'Cargo.lock', 'Cargo.toml'}, 'observer file set')
    for name, expected in locked.items():
        check(sha(read(src / name)) == expected, 'observer source mismatch ' + name)
    for name in SPAN_CODE:
        check(read(runtime / 'spans' / name) == read(BASE / 'spans' / name), 'parser input ' + name)


def inspect(runtime):
    """Record actual binary and standard library hashes, including path-dependent rebuilds."""
    toolchain()
    source_checks(runtime)
    driver = runtime / 'tc/bin/miri-observe'
    span = runtime / 'spans/target/release/review-spans'
    for key in ('bin/rustc', next(k for k in ENV['files'] if k.endswith('.dylib'))):
        check(sha(read(runtime / 'tc' / key)) == ENV['files'][key], 'compiler runtime changed')
    sysroots = {}
    for platform_id in ENV['sysroots']:
        root = runtime / 'sysroot/lib/rustlib' / platform_id
        check(any((root / 'lib').glob('libstd-*.rlib')) and any((root / 'lib').glob('libcore-*.rlib')),
              'missing sysroot ' + platform_id)
        sysroots[platform_id] = mark({p.relative_to(root).as_posix(): sha(read(p))
                                     for p in root.rglob('*') if p.is_file()})
    return dict(schema='miragent-miri-runtime/1', compiler=SOURCE, host=HOST,
                observer=sha(read(driver)), spans=sha(read(span)), sysroots=sysroots,
                environment=sha(read(PARENT / 'environment.json')),
                sources=sha(read(BASE / 'observer/sources.json')))


def validate_identity(data):
    keys = {'schema','compiler','host','observer','spans','sysroots','environment','sources'}
    check(set(data) == keys and data['schema'] == 'miragent-miri-runtime/1'
          and data['compiler'] == SOURCE and data['host'] == HOST
          and data['environment'] == sha(read(PARENT / 'environment.json'))
          and data['sources'] == sha(read(BASE / 'observer/sources.json'))
          and set(data['sysroots']) == set(ENV['sysroots']), 'runtime identity')
    from common import digest
    check(all(digest(x) for x in [data['observer'], data['spans'], *data['sysroots'].values()]),
          'runtime digest')


def doctor(runtime):
    expected = load(runtime / 'runtime.json')
    validate_identity(expected)
    actual = inspect(runtime)
    check(expected == actual, 'runtime changed since setup')
    subprocess.run(SANDBOX + [str(runtime / 'tc/bin/miri-observe'), '--version'],
                   check=True, stdout=subprocess.PIPE)
    return actual
