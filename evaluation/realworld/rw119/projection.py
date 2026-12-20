"""Build method-only source views from pinned archives. Never extract or run a crate."""
import io
import re
import tarfile
from pathlib import Path, PurePosixPath
from .common import ROOT, SCORING, check, ids, jsonlines, load, mark, read, sha, verify_files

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


def package(i, archive_hash, tree_hash):
    check(re.fullmatch('[AL]-[0-9]{3}', i), 'unknown ID')
    path = ROOT / ('Miragent-A120' if i.startswith('A') else 'Miragent-L62') / 'cases' / i
    card = load(path / 'task.json')
    file = card['source_archive']
    check(card['a_id'] == i and safe_name(file) and file.startswith('source/'), 'package route ' + i)
    data = read(path / file)
    check(sha(data) == archive_hash == card['source_sha256'], 'archive ' + i)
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


def legacy(body, parser):
    """Redact comments and annotated tests. The generated mask is portable without the parser."""
    tree = parser.parse(body)
    spans = []

    def mark_node(node):
        spans.append((node.start_byte, node.end_byte))

    todo = [tree.root_node]
    while todo:
        node = todo.pop()
        if node.type in ('line_comment', 'block_comment'):
            mark_node(node)
            continue
        if node.type in ('attribute_item', 'inner_attribute_item'):
            text = re.sub(rb'\s+', b'', node.text)
            if re.search(rb'^#!?\[(?:doc\b|cfg_attr\(docsrs)', text):
                mark_node(node)
            if re.search(rb'^#\[(?:(?:\w+::)*(?:test|bench)\b|cfg\((?:test\b|any\([^)]*\btest\b))', text):
                last = node.next_named_sibling
                while last and last.type in ('attribute_item', 'line_comment', 'block_comment'):
                    last = last.next_named_sibling
                check(last is not None, 'unattached test attribute')
                spans.append((node.start_byte, last.end_byte))
        if node.type == 'mod_item':
            name = node.child_by_field_name('name')
            if name and re.fullmatch(rb'(tests?|bench(es)?|test_\w+)', name.text):
                mark_node(node)
        todo.extend(node.named_children)
    out = bytearray(body)
    for a, b in spans:
        out[a:b] = re.sub(rb'[^\r\n]', b' ', body[a:b])
    return b'\n'.join(re.sub(rb'[^\r]', b' ', x) if FORBIDDEN.search(x) else x for x in bytes(out).split(b'\n'))


def build_masks(s, controlled):
    # Only maintainers rebuilding the initial mask need tree-sitter. Consumers use the checked ranges.
    from tree_sitter import Language, Parser
    import tree_sitter_rust
    parser = Parser(Language(tree_sitter_rust.language()))
    rows = []
    for i in s.all:
        f = s.formal[i]
        archive, old = f['original_archive'], f['original_tree']
        _, originals = package(i, archive, old)
        if i in s.a:
            location = controlled / 'repair-evaluation/inputs' / i
            expected = load(location / 'boundary.json')
            check(mark(expected) == s.old_suite[i]['input'], 'original projection ' + i)
            visible = {n: read(location / n) for n in expected['files'] if library(n)}
        else:
            visible = {n: legacy(body, parser) for n, body in originals.items() if not TEST_FILE.search(n)}
            visible = {n: b for n, b in visible.items() if b.strip()}
        boundary = view(i, archive, old, originals, visible)
        if i in s.a:
            check(boundary == expected, 'A boundary ' + i)
        masks = {}
        for n, b in visible.items():
            src = originals[n]
            masks[n] = [list(m.span()) for m in MASK.finditer(b) if m.group() != src[m.start():m.end()]]
            check(hide(src, masks[n]) == b, 'irreversible projection ' + i)
        rows.append(dict(a_id=i, archive=archive, old=old, input=mark(boundary),
                         content=boundary['content'], masks=masks))
    return {'masks.jsonl': jsonlines(rows)}


def project(row):
    i = row['a_id']
    tree, raw = package(i, row['archive'], row['old'])
    visible = {n: hide(raw[n], spans) for n, spans in row['masks'].items()}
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


def verify(s, controlled=None, create=False):
    if controlled:
        verify_files(SCORING, build_masks(s, controlled.resolve()), create)
    rows = ids(SCORING / 'masks.jsonl')
    check(sorted(rows) == s.all, 'projection scope')
    for i, row in rows.items():
        check(row['archive'] == s.inputs[i]['source_sha256'] and row['old'] == s.formal[i]['original_tree'],
              'projection origin ' + i)
        boundary = project(row)[0]
        if i in s.a:
            check(mark(boundary) == s.old_suite[i]['input'], 'A input ' + i)
        else:
            check(all(boundary['files'][p]['editable'] for p in s.admitted[i]['repair']['files']),
                  'repair file out of scope ' + i)
    return rows
