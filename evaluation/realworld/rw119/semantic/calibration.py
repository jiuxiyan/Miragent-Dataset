"""P5.143. Check privacy boundaries and the evidence of functional sensitivity."""
import re
from collections import Counter

from ..common import (RW, DELIVERY, SCORING, check, ids, index, jsonlines, mark, packed,
                      read, records, sha, verify_files)
from ..projection import project
from .baseline import BASELINE, private
from .controls import PILOT, BULK, generate
from .design import design

CALIBRATION = RW / 'P5.143'
PINS = {'P5.143': '2205f1ada3e3f61c2225f143449ff9a270aae5869b0c3416222dd4ab25564bb7', 'P5.144': '3e230280ef487f7ac63be22c07d5419eb47334d1fd7a87d874c1e43e9148e17b'}


def compact(text):
    return re.sub(rb'\s+', b'', text)


def scan(root, pairs, subdir=None):
    """An exact body or client match is a blocker. Do not infer immunity to paraphrases."""
    from tree_sitter import Language, Parser
    import tree_sitter_rust
    parser = Parser(Language(tree_sitter_rust.language()))
    store = private(root)
    pool = store / subdir if subdir else store
    old = ids(BASELINE / 'sources.jsonl')
    masks = ids(SCORING / 'masks.jsonl')
    clients = {r['a_id']: r['client_plan'] for r in pairs}
    seen = set()
    results = {}
    prior = [compact(read(p)) for folder in ('fr7', 'prior')
             for p in (store / 'ledger' / folder).glob('*/*.rs')]
    check(len(prior) == 150, 'history census')
    if subdir:
        previous = list((store / 'source').glob('*.rs'))
        check(len(previous) == 119, 'primary client census')
        prior.extend(compact(read(p)) for p in previous)
    for i, p in clients.items():
        body = read(pool / 'source' / (i + '.rs'))
        node = parser.parse(body).root_node
        check(not node.has_error and sha(body) == p['source'], 'client syntax ' + i)
        main, = [n for n in node.named_children if n.type == 'function_item'
                 and n.child_by_field_name('name').text == b'main']
        raw = compact(main.child_by_field_name('body').text)
        check(len(raw) >= (40 if subdir else 64) and raw not in seen and not any(raw in x for x in prior),
              'reused or empty normal body ' + i)
        seen.add(raw)
        calls = []
        work = [node]
        while work:
            n = work.pop()
            if n.type == 'macro_invocation' and n.child_by_field_name('macro').text == b'observe':
                calls.append(n)
            work.extend(n.named_children)
        calls.sort(key=lambda n: n.start_byte)
        spans = []
        for ix, call in enumerate(calls, 1):
            check(re.match(rb'observe!\(\s*%d\s*,' % ix, call.text), 'assertion order ' + i)
            spans.append(sha(call.text))
        check(len(spans) == len(set(spans)) == p['cases'], 'assertion census ' + i)
        view, visible, archives, library = project(masks[i])
        hashes = {p['client'], p['source']}
        check(not hashes.intersection(archives.values()) and
              not any(raw in compact(b) for b in visible.values()) and
              not any(raw in compact(b) for b in library.values()) and
              not hashes.intersection(sha(b) for b in visible.values()),
              'supplement exposed or reused ' + i)
        results[i] = dict(a_id=i, projection=view['content'], client=p['client'],
                          previous=mark(old[i]), normalized_main=sha(raw), sites=spans)
    return results


def contrast_rows(pairs, scans, protocol):
    tasks = ids(DELIVERY / 'tasks.jsonl')
    prior = ids(BASELINE / 'sources.jsonl')
    old_files = {p['client'] for row in prior.values() for p in row['parts']}
    old_files.update(r['prior_file'] for r in prior.values() if r['prior_file'])
    sites, clients, bodies = set(), set(), set()
    rows = []
    for item in pairs:
        i = item['a_id']
        proof = scans[i]
        plan = item['client_plan']
        check(proof['client'] == plan['client'] and proof['projection'] == tasks[i]['visible_sha256']
              and proof['previous'] == mark(prior[i]) and len(proof['sites']) == plan['cases']
              and proof['client'] not in old_files | clients and proof['normalized_main'] not in bodies,
              'isolation ' + i)
        bodies.add(proof['normalized_main'])
        clients.add(proof['client'])
        for j, goal in enumerate(q for q in protocol if q['a_id'] == i):
            site = proof['sites'][j]
            check(site not in sites and plan['checks'][j] == goal['check'], 'duplicate observation ' + i)
            sites.add(site)
            row = dict(a_id=i, goal=goal['goal'], check=goal['check'], client=plan['client'], assertion=site)
            for side in ('old', 'reference'):
                rec = item[side]
                observed = rec['observations']
                row[side] = dict(receipt=sha(packed(rec)), positive=observed[0]['stdout'],
                                 negative=mark(observed[j+3]), ordinal=j+1)
            rows.append(row)
    return rows


def validate(stage, root=None, create=False):
    check(stage in (CALIBRATION, BULK), 'wrong validation stage')
    stages = (PILOT,) if stage == CALIBRATION else (PILOT, BULK)
    pairs = [p for s in stages for p in generate(s, root, create and s == BULK)]
    pairs.sort(key=lambda x: x['a_id'])
    protocol = design(root)
    scans = scan(root, pairs) if root else ids(stage / 'isolation.jsonl')
    check(list(scans) == [r['a_id'] for r in pairs], 'missing private check')
    rows = contrast_rows(pairs, scans, protocol)
    if stage == BULK:
        pilot = ids(CALIBRATION / 'isolation.jsonl')
        check(all(scans[i] == v for i, v in pilot.items()) and
              [r for r in rows if r['a_id'] in pilot] == records(CALIBRATION / 'contrasts.jsonl'),
              'changed pilot evidence')
    size = len(pairs)
    stats = dict(tasks=size, registered_goals=len(rows), positive_processes=6*size, false_rejections=0,
                 negative_processes=2*len(rows), detected=2*len(rows), misses=0,
                 method_trials=0, evidence=mark([rows, list(scans.values())]))
    check(stats['evidence'] == PINS[stage.name], 'calibration pin')
    verify_files(stage, {'isolation.jsonl': jsonlines(scans.values()), 'contrasts.jsonl': jsonlines(rows),
                         'calibration.json': packed(stats)}, create)
    return stats


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage', choices=('pilot', 'all'))
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(validate(CALIBRATION if a.stage == 'pilot' else BULK, a.controlled, a.create))
