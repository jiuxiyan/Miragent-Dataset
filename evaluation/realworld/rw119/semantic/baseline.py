"""P5.140. Reconcile the 119 contracts, historical sources and actual reference trees."""
from collections import Counter
from pathlib import Path

from ..common import (DELIVERY, REPAIR, RR, RW, SCORING, Snapshot, check, digest, ids,
                      index, jsonlines, load, mark, packed, read, records, sha, table, verify_files)

BASELINE = RW / 'P5.140'
TAG = '3dd392a200785c99929db9ec5feb3cee526ff349'
PRIOR = '969e9cf0722c031be18e9ebb20c3ab5ba6f89323'
FR7 = 'c65411c18cc1244f0e1f1579956f54ea934a421b0d13b116e96801d185624ff0'
WAVES = {'1A': 4, '1B': 1, '1C': 5, '2A': 6, '2B': 30, '3': 73}


def private(root):
    return Path(root).resolve() / 'semantic119'


def goals():
    """Preserve public requirement order within a goal. Use independent identity checks."""
    result = {}
    pairs = {}
    for req in table(DELIVERY / 'requirements.csv'):
        goal, profile = req['slot'].rsplit('/', 1)
        i = req['a_id']
        key = (i, req['client'], req['selector'])
        check(profile == req['profile'] and pairs.setdefault(key, goal) == goal, 'goal selector ' + i)
        result.setdefault(i, {}).setdefault(goal, []).append(req)
    check(len(pairs) == sum(map(len, result.values())) == 172 and
          len(result) == 119 and len({q['binding'] for by_id in result.values()
                                     for rows in by_id.values() for q in rows}) == 456, 'goal census')
    return {i: dict(sorted(v.items())) for i, v in sorted(result.items())}


def batch(i, task, prior, adapted):
    if i in ('L-038', 'L-053', 'L-054', 'L-061'):
        return '1A'
    if i == 'L-026':
        return '1B'
    if 'limited_coverage' in task['flags']:
        return '1C'
    if i.startswith('A-') and prior[0]['direct_assertions'] == 1:
        return '2A'
    if (adapted or i in ('L-023', 'L-024') or task['semantic_decision'] != 'confirmed'
            or task['ordinary'] in ('unregistered', 'empty') or task['goals'] >= 3
            or 'prior_variance' in task['flags'] or any(s.startswith('ordinary_attributed') for s in task['flags'])):
        return '2B'
    return '3'


def supplement(i, task, part, controls, root):
    rows = [r for r in controls if r['a_id'] == i]
    check(sorted(r['series'] for r in rows) == ['dev', 'release'], 'maintenance control count ' + i)
    for r in rows:
        check(r['source_tree'] == task['verified_tree'] and r['revision'] == task['reference'] and
              r['native'] == r['miri'] == 'match' and digest(r['primary']), 'maintenance control ' + i)
        if root:
            link = load(private(root) / 'ledger/links' / i / (r['series'] + '.json'))
            path = root / link['path']
            check(root in path.resolve().parents and path.name == 'outcome.json' and
                  link['sha256'] == sha(read(path)) == r['primary'], 'maintenance receipt ' + i)
            doc = load(path)
            check(doc['source_tree'] == task['verified_tree'] and doc['a_id'] == i
                  and all(doc[k] == part[k] for k in ('client', 'expected', 'environment', 'lock'))
                  and all(sha(read(path.parent / k)) == part['expected'] for k in ('run.stdout', 'miri.stdout')),
                  'maintenance result ' + i)
    return {r['series']: r['primary'] for r in rows}


def freeze(root=None, create=False):
    s = Snapshot()
    tasks = ids(DELIVERY / 'tasks.jsonl')
    old = index(load(DELIVERY / 'suite.json')['tasks'])
    held = ids(DELIVERY / 'heldout.jsonl')
    meta = load(DELIVERY / 'manifest.json')
    g = goals()
    check(meta['suite'] == FR7 and read(DELIVERY / 'suite.json') == read(SCORING / 'suite.json') and
          sorted(g) == sorted(tasks) == sorted(old) == sorted(held) == s.all, 'fr-7 identity')
    hist = index(table(REPAIR / 'P5.75/cases.csv'))
    ref = index([x for x in table(REPAIR / 'P5.75/receipts.csv')
                 if x['selected'] == 'True' and x['side'] == 'reference'])
    controls = records(RR / 'controls.jsonl')
    sources = {}
    if root:
        root = Path(root).resolve()
        ledger = private(root) / 'ledger'
        sources = {i: load(ledger / 'sources' / (i + '.json')) for i in s.all}
    else:
        sources = ids(BASELINE / 'sources.jsonl')
    check(sorted(sources) == s.all, 'source census')
    changes, frozen, external, previous = [], [], set(), set()
    for i in s.all:
        t, item, reg = tasks[i], held[i], sources[i]
        parts = item['parts']
        check(reg['a_id'] == i and reg['old_tree'] == PRIOR and len(parts) == len(reg['parts']) == t['subchecks']
              and reg['batch'] == batch(i, t, reg['parts'], i in s.a and hist[i]['adapted'] == 'True')
              and reg['shared_functions'] == (5 if i in ('L-023', 'L-024') else 0), 'source identity ' + i)
        reqs = old[i]['requirements']
        check([q['binding'] for q in reqs if q['slot'] == 'heldout' and q['kind'] == 'semantic']
              == [item['binding']] == [t['heldout']] and old[i]['id'] == t['contract']
              and len(g[i]) == t['goals'] and len(reqs) == t['configurations'] + 1
              and {q['binding'] for q in reqs if q['kind'] == 'target'} == set(t['bindings']), 'slots ' + i)
        if i in s.l:
            check(digest(reg['prior_file']) and reg['prior_entries'] in (5, 6), 'separate historical test ' + i)
            if root:
                check(sha(read(ledger / 'prior' / i / 'historical.rs')) == reg['prior_file'], 'prior file ' + i)
        else:
            check(reg['prior_file'] is None and reg['prior_entries'] == 0, 'unexpected previous file')
        for p, source in zip(parts, reg['parts']):
            if i in s.a:
                origin = hist[i]['control']
            elif p['mode'] == 'suite_subset':
                origin = 'crate_test'
            else:
                clients = s.formal[i]['legacy']['evaluation_entry']['clients']
                origin, = [v['authorisation'] for v in clients.values() if v.get('sha256') == p['client']]
            check(source['client'] == p['client'] and source['origin'] == origin
                  and source['entries'] == p.get('count', 1) and source['direct_assertions'] > 0
                  and source['old_git_blob'] is (origin == 'halurust'), 'source metadata ' + i)
            if source['old_git_blob']:
                previous.add(i)
            if i != 'L-038':
                external.add(p['client'])
                if root:
                    check(sha(read(ledger / 'fr7' / i / (p['client'] + '.rs'))) == p['client'], 'fr7 client ' + i)
        if i in s.a and ref[i]['source_tree'] != t['verified_tree']:
            changes.append(dict(a_id=i, selected=ref[i]['source_tree'], actual=t['verified_tree'],
                                revision=t['reference'], historical=parts[0]['reference'],
                                receipts=supplement(i, t, parts[0], controls, root)))
        frozen.append(dict(a_id=i, contract=t['contract'], group=t['group'], crate_unit=t['crate_group'],
                           input=t['input'], projection=t['visible_sha256'], old=t['original_tree'],
                           reference=t['verified_tree'], heldout=t['heldout'], evidence=mark(parts),
                           provenance=mark(reg), goals=list(g[i]), bindings=t['bindings']))
    check(len(external) == 121 and not external.intersection(q['client'] for q in s.reqs) and len(changes) == 14
          and previous == {'L-026', 'L-053', 'L-054', 'L-061'} and
          sum(x['prior_entries'] for x in sources.values()) == 153 and
          Counter(x['batch'] for x in sources.values()) == WAVES, 'baseline populations')
    files = {'sources.jsonl': jsonlines(sources[i] for i in s.all), 'freeze.jsonl': jsonlines(frozen),
             'maintenance.jsonl': jsonlines(changes)}
    base = dict(branch_commit=TAG, prior_snapshot=PRIOR, suite=FR7, release='P5.139',
                frozen90=meta['original_prefix_sha256'], counts=meta['counts'],
                delivery={name: sha(read(DELIVERY / name)) for name in (
                    'README.md', 'SHA256SUMS', 'heldout.jsonl', 'index.html', 'index.zh.csv', 'legacy62.csv',
                    'manifest.json', 'requirements.csv', 'suite.json', 'tasks.jsonl', 'units.csv')},
                records={k: sha(v) for k, v in files.items()})
    check(mark(base) == 'f6441b49c546c734bd8d62145e4bed30c30c9ade3cc7bf10ce63cd1326003dd0', 'baseline pin')
    verify_files(BASELINE, dict(files, **{'baseline.json': packed(base)}), create)
    return base


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled', type=Path)
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(mark(freeze(a.controlled, a.create)))
