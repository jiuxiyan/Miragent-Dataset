"""Build method-only source views from pinned archives. Never extract or run a crate."""
import io
from functools import lru_cache
import re
import tarfile
from pathlib import Path, PurePosixPath
from .common import DELIVERY, INPUTS, SOURCES, check, ids, mark, read, sha

SCOPE = 'miragent-repair-fr-1'
TEST_FILE = re.compile(r'(^|/)(?:tests?|benches?|examples?|fixtures?|test_data)(?:/|\.rs$|_)|_tests?\.rs$')
FORBIDDEN = re.compile(rb'(?i)\b(?:RUSTSEC-|CVE-\d{4}|GHSA-|https?://|miragent|halurust)|'
                       rb'\b(?:include|include_str|include_bytes)\s*!|#\s*\[\s*(?:test|bench)\b')
MASK = re.compile(rb'[ \r\n]+')


def safe_name(name):
    p = PurePosixPath(name)
    return (not p.is_absolute() and name == p.as_posix() and not set(name.split('/')) & {'', '.', '..'}
            and '\\' not in name and ':' not in name and all(ord(c) >= 32 for c in name))


def library(name):
    return (name.startswith('src/') or name == 'lib.rs') and name.endswith('.rs') and safe_name(name)


@lru_cache(maxsize=1)
def archives():
    return {i: Path(t['archive']).name for i, t in ids(DELIVERY / 'tasks.jsonl').items()}


def package(i, archive_hash, tree_hash):
    check(re.fullmatch('[AL]-[0-9]{3}', i) and i in archives(), 'unknown ID')
    file = archives()[i]
    check(safe_name(file) and file.endswith('.crate'), 'archive name ' + i)
    data = read(SOURCES / file)
    check(sha(data) == archive_hash, 'archive ' + i)
    tree, content = {}, {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        for member in tar:
            if member.isdir():
                continue
            prefix, sep, name = member.name.partition('/')
            check(member.isfile() and prefix == Path(file).stem and sep and safe_name(name), 'member ' + i)
            body = tar.extractfile(member).read()
            h = sha(body)
            check(tree.get(name, h) == h, 'conflicting archive entries')
            tree[name] = h
            if library(name):
                content[name] = body
    check(mark(tree) == tree_hash and content, 'source tree ' + i)
    return tree, content


def ranges(before, after):
    result = []
    for n, (x, y) in enumerate(zip(before.split(b'\n'), after.split(b'\n')), 1):
        if x == y and x.strip():
            if result and result[-1][1] == n - 1:
                result[-1][1] = n
            else:
                result.append([n, n])
    return result


def view(i, archive, tree_hash, originals, visible):
    layout = {}
    for name, content in visible.items():
        base = originals[name]
        check(len(base) == len(content) and len(base.split(b'\n')) == len(content.split(b'\n')),
              'projection line count ' + i)
        layout[name] = dict(original=sha(base), visible=sha(content), lines=1 + base.count(b'\n'),
                            editable=ranges(base, content))
    check(any(v['editable'] for v in layout.values()), 'empty projection ' + i)
    return dict(scope=SCOPE, a_id=i, source=archive, source_tree=tree_hash,
                content=mark({n: item['visible'] for n, item in layout.items()}), files=layout)


def hide(body, spans):
    out = bytearray(body)
    end = 0
    for begin, stop in spans:
        check(end <= begin < stop <= len(body), 'invalid redaction')
        out[begin:stop] = re.sub(rb'[^\r\n]', b' ', body[begin:stop])
        end = stop
    return bytes(out)


def project(row):
    i = row['a_id']
    tree, raw = package(i, row['archive'], row['old'])
    visible = {}
    for n, spans in row['masks'].items():
        check(library(n) and n in raw, 'unknown source ' + i)
        body = read(INPUTS / i / n)
        check(body == hide(raw[n], spans), 'input differs from frozen projection ' + i)
        visible[n] = body
    boundary = view(i, row['archive'], row['old'], raw, visible)
    check(mark(boundary) == row['input'] and row['content'] == boundary['content'], 'edit scope ' + i)
    if i.startswith('L'):
        check(all(not TEST_FILE.search(n) and not FORBIDDEN.search(v) for n, v in visible.items()),
              'private material ' + i)
    if i == 'L-038':
        name = 'src/compact1/number.rs'
        at = raw[name].rfind(b'#[cfg(test)]')
        check(at >= 0 and not visible[name][at:].strip(), 'unprotected internal checks')
    return boundary, visible, tree, raw
