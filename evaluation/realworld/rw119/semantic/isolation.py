"""Cross-task exact source audit for the 127 additional held-out clients."""
import io
import re
import tarfile

from ..common import (DELIVERY, ROOT, SCORING, check, ids, load, mark, packed, read, sha, verify_files)
from ..projection import project
from .baseline import private
from .calibration import compact
from .release import RELEASE, registry

PIN = 'fdc8116095efa30ba2586e73bf584f504c91b3936a34008d76d38e07873a2851'


def programs(store, held):
    from tree_sitter import Language, Parser
    import tree_sitter_rust
    parser = Parser(Language(tree_sitter_rust.language()))
    files, bodies, sites = set(), set(), set()
    for i, rule in held.items():
        for p in rule['supplements']:
            if p['layer'] == 'ownership':
                folder = store / 'correction' / i
                path, original = folder / 'main.rs', folder / 'source.rs'
            else:
                folder = store / 'focus' if p['layer'] == 'focus' else store
                path, original = folder / 'fixtures' / i / 'main.rs', folder / 'source' / (i + '.rs')
            code, body = read(path), read(original)
            check(sha(code) == p['client'] and code.endswith(body)
                  and not {sha(code), sha(body)}.intersection(files), 'duplicate client ' + i)
            files.update((sha(code), sha(body)))
            node = parser.parse(code).root_node
            check(not node.has_error, 'invalid client syntax ' + i)
            main, = [c for c in node.named_children if c.type == 'function_item'
                     and c.child_by_field_name('name').text == b'main']
            text = compact(main.child_by_field_name('body').text)
            check(len(text) >= 40 and text not in bodies, 'short or identical main ' + i)
            bodies.add(text)
            calls, pending = [], [node]
            while pending:
                cur = pending.pop()
                if cur.type == 'macro_invocation' and cur.child_by_field_name('macro').text == b'observe':
                    calls.append(cur)
                pending.extend(cur.named_children)
            check(len(calls) == len(p['checks']), 'assertion count ' + i)
            for j, call in enumerate(sorted(calls, key=lambda n: n.start_byte), 1):
                check(re.match(rb'observe!\(\s*%d\s*,' % j, call.text) and sha(call.text) not in sites,
                      'shared observation ' + i)
                sites.add(sha(call.text))
    check((len(bodies), len(files), len(sites)) == (127, 254, 181), 'isolation census')
    return files, bodies, sites


def scan(root):
    store = private(root)
    _, held = registry()
    files, bodies, sites = programs(store, held)
    expressions = re.compile(b'|'.join(re.escape(b) for b in sorted(bodies)))
    examined = set()

    def compare(b):
        h = sha(b)
        if h not in examined:
            check(h not in files and not expressions.search(compact(b)), 'held-out source overlap')
            examined.add(h)
        return h

    prior = [compare(read(path)) for kind in ('prior', 'fr7')
             for path in (store / 'ledger' / kind).glob('*/*.rs')]
    check(len(prior) == 150, 'incomplete historical sample')
    public = {p.relative_to(ROOT).as_posix(): compare(read(p)) for location in ('Miragent-A120', 'evaluation')
              for p in (ROOT / location).rglob('*.rs')}
    check(len(public) == 4587, 'unexpected public Rust source census')
    trees, inputs = {}, {}
    masks = ids(SCORING / 'masks.jsonl')
    tasks = ids(DELIVERY / 'tasks.jsonl')
    for i in held:
        view, visible, hashes, _ = project(masks[i])
        # project() returns the hashes for all members but bytes only for the library.
        data = read(ROOT / tasks[i]['archive'])
        check(sha(data) == masks[i]['archive'], 'archive pin ' + i)
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
            archive = {m.name.partition('/')[2]: compare(tar.extractfile(m).read()) for m in tar if m.isfile()}
        check(mark({n: compare(v) for n, v in visible.items()}) == view['content']
              and archive == hashes, 'projection identity ' + i)
        trees[i], inputs[i] = mark(hashes), view['content']
    return dict(clients=len(bodies), sites=len(sites), bodies=mark(sorted(map(sha, bodies))),
                files=mark(sorted(files)), historical=len(prior), previous=mark(sorted(prior)),
                public_rust=len(public), public_pin=mark(public), archives=len(trees), archive_pin=mark(trees),
                projections=len(inputs), projection_pin=mark(inputs), distinct_files=len(examined),
                exact_file_hits=0, exact_body_hits=0, runtime_audited=False, method_trials=0)


def verify(root=None):
    result = scan(root) if root else load(RELEASE / 'isolation.json')
    check(mark(result) == PIN, 'global isolation pin')
    verify_files(RELEASE, {'isolation.json': packed(result)})
    return result
