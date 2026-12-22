"""Build method-only source views from pinned archives. Never extract or run a crate."""
import io
from functools import lru_cache
import re
import tarfile
from pathlib import Path, PurePosixPath
from .common import DELIVERY, INPUTS, SOURCES, check, ids, mark, read, series, sha
from .english import PAIRS, POOL_LINES, POOL_VIEW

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
    check(re.fullmatch('R-[0-9]{3}', i) and i in archives(), 'unknown ID')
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


def view(i, archive, tree_hash, originals, masked, visible):
    layout = {}
    for name, content in visible.items():
        base, hidden = originals[name], masked[name]
        check(len(base) == len(hidden) and base.count(b'\n') == hidden.count(b'\n') == content.count(b'\n'),
              'projection line count ' + i)
        digest = sha(content)
        pin = PAIRS.get((i, name))
        if pin is None:
            check(content == hidden, 'input differs from frozen projection ' + i)
        else:
            check(mark([sha(hidden), digest]) == pin, 'English projection ' + i)
            check(all(x == y or (x == z and x.strip() and y.strip()) for x, y, z in
                      zip(hidden.split(b'\n'), content.split(b'\n'), base.split(b'\n'))),
                  'localized protected line ' + i)
        # Editing rights come from the original masks, independent of translation.
        layout[name] = dict(original=sha(base), visible=digest, lines=1 + base.count(b'\n'),
                            editable=ranges(base, hidden))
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


def edit_baseline(record, base, projected):
    """Use consistent local names when applying an edit to the translated pool.

    The caller has already checked the original and visible hashes and returned
    the unmodified upstream bytes for a no-op. Preserve all other upstream lines.
    """
    if record['visible'] != POOL_VIEW:
        return base
    check(sha(projected) == POOL_VIEW and sha(base) == record['original'], 'pool source')
    target, source = base.split(b'\n'), projected.split(b'\n')
    for n in POOL_LINES:
        check(any(a <= n <= z for a, z in record['editable']), 'protected local name')
        target[n - 1] = source[n - 1]
    return b'\n'.join(target)


def project_unbound(row):
    """Derive the input boundary from the archive and approved source views."""
    i = row['a_id']
    tree, raw = package(i, row['archive'], row['old'])
    masked, visible = {}, {}
    for n, spans in row['masks'].items():
        check(library(n) and n in raw, 'unknown source ' + i)
        masked[n] = hide(raw[n], spans)
        visible[n] = read(INPUTS / i / n)
    boundary = view(i, row['archive'], row['old'], raw, masked, visible)
    if series(i) == 'L':
        check(all(not TEST_FILE.search(n) and not FORBIDDEN.search(v) for n, v in visible.items()),
              'private material ' + i)
    if i == 'R-105':
        name = 'src/compact1/number.rs'
        at = raw[name].rfind(b'#[cfg(test)]')
        check(at >= 0 and not visible[name][at:].strip(), 'unprotected internal checks')
    return boundary, visible, tree, raw


def project(row):
    result = project_unbound(row)
    boundary = result[0]
    check(mark(boundary) == row['input'] and row['content'] == boundary['content'],
          'edit scope ' + row['a_id'])
    return result
