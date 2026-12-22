"""Build a Cargo directory source from crates.io archives pinned by the released locks."""
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile
import time
import urllib.request

from rw119.common import SOURCES, check, read, sha

NAME = re.compile(r'[A-Za-z0-9_-]+')
VERSION = re.compile(r'[0-9][0-9A-Za-z.+_-]*')


def locked(data):
    """Parse the package stanzas produced by Cargo, including older v1 checksum lines."""
    text = data.decode()
    meta = {(n, v): d for n, v, d in re.findall(
        r'^"checksum ([^ ]+) ([^ ]+) \([^)]+\)" = "([a-f0-9]{64})"', text, re.M)}
    out = {}
    for body in re.split(r'(?m)^\[\[package\]\]\s*$', text)[1:]:
        fields = dict(re.findall(r'(?m)^(name|version|source|checksum) = "([^"]*)"', body))
        if 'source' not in fields:
            continue
        n, v = fields['name'], fields['version']
        d = fields.get('checksum', meta.get((n, v)))
        check(NAME.fullmatch(n) and VERSION.fullmatch(v) and d and re.fullmatch('[0-9a-f]{64}', d)
              and fields['source'] == 'registry+https://github.com/rust-lang/crates.io-index',
              'invalid Cargo registry entry for ' + n)
        check(out.setdefault((n, v), d) == d, 'conflicting checksum ' + n)
    return out


def collect(paths):
    packages = {}
    for path in sorted(paths):
        for key, digest in locked(read(path)).items():
            check(packages.setdefault(key, digest) == digest, 'inconsistent locks')
    return packages


def unpack(data, destination, digest):
    check(sha(data) == digest, 'archive checksum ' + destination.name)
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        root = Path(scratch) / 'unpacked'
        files = {}
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
            for entry in tar:
                if entry.isdir():
                    continue
                prefix, _, rel = entry.name.partition('/')
                p = PurePosixPath(rel)
                check(prefix == destination.name and entry.isfile() and rel and p.as_posix() == rel
                      and not p.is_absolute() and '..' not in p.parts and '\\' not in rel,
                      'unsafe archive member in ' + destination.name)
                path = root / p
                path.parent.mkdir(parents=True, exist_ok=True)
                raw = tar.extractfile(entry).read()
                if rel in files:
                    check(files[rel] == sha(raw), 'conflicting archive entry')
                    continue
                with path.open('xb') as f:
                    f.write(raw)
                if entry.mode & 0o111:
                    path.chmod(0o700)
                files[rel] = sha(raw)
        check('Cargo.toml' in files, 'missing manifest')
        with (root / '.cargo-checksum.json').open('x') as f:
            json.dump(dict(package=digest, files=files), f, sort_keys=True)
        root.rename(destination)


def validate(directory, digest):
    info = json.loads(read(directory / '.cargo-checksum.json'))
    check(info['package'] == digest, 'vendor package mismatch ' + directory.name)
    actual = {}
    for p in directory.rglob('*'):
        check(not p.is_symlink(), 'symlink in vendor')
        if p.is_file() and p != directory / '.cargo-checksum.json':
            actual[p.relative_to(directory).as_posix()] = sha(read(p))
    check(actual == info['files'] and 'Cargo.toml' in actual, 'vendor files changed ' + directory.name)


def obtain(root, item, offline):
    (n, v), h = item
    name = n + '-' + v
    out = root / 'vendor' / name
    if out.exists():
        validate(out, h)
        return
    filename = name + '.crate'
    cached = root / 'cache' / filename
    home = Path(os.environ.get('CARGO_HOME', Path.home() / '.cargo'))
    for file in [cached, SOURCES / filename, *(home / 'registry/cache').glob('*/' + filename)]:
        if file.is_file() and not file.is_symlink():
            raw = file.read_bytes()
            if sha(raw) == h:
                unpack(raw, out, h)
                return
    if offline:
        raise OSError('no verified local copy of ' + filename)
    for retry in range(4):
        try:
            with urllib.request.urlopen('https://static.crates.io/crates/' + n + '/' + filename, timeout=60) as r:
                data = r.read()
            check(sha(data) == h, 'wrong download hash ' + filename)
            break
        except OSError:
            if retry == 3:
                raise
            time.sleep(1 << retry)
    cached.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=cached.parent, delete=False) as f:
        f.write(data)
    os.replace(f.name, cached)
    unpack(data, out, h)


def vendor_for(vendor, work, lock):
    # Old Cargo parses even unrelated manifests from a directory source.
    # Keep each lock in its own directory so modern edition manifests do not break it.
    d = work / 'locked' / sha(lock)
    d.mkdir(parents=True, exist_ok=True)
    for (n, v), h in locked(lock).items():
        name = n + '-' + v
        original = vendor / name
        if not original.is_dir():
            raise OSError('missing dependency ' + name + ' (run setup)')
        check(json.loads(read(original / '.cargo-checksum.json'))['package'] == h, 'vendor identity ' + name)
        link = d / name
        if not link.is_symlink():
            link.symlink_to(original, target_is_directory=True)
        check(link.resolve() == original, 'wrong dependency path')
    return d
