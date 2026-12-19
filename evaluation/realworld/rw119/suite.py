"""Build fr-7 contracts and deterministic old-to-new bindings. No receipt is a method submission."""
from .common import (SCORING, EVIDENCE, BEHAVIOR, Snapshot, check, ids, index, jsonlines,
                     mark, packed, read, records, sha, verify_files)
from .evidence import Receipts
from . import projection
import re

VERSION = 'fr-7'
SCHEMA = 'miragent-fr-v1'


def test_inventory(stdout):
    """Account for libtest --nocapture, which can put output between the test name and 'ok'."""
    counts = re.findall(rb'(?m)^test result: ok\. ([0-9]+) passed; 0 failed;', stdout)
    names = re.findall(rb'(?m)^test (.+?) \.\.\. ', stdout)
    if not counts or not names or sum(map(int, counts)) != len(names):
        return None
    return sorted(sha(n) for n in names)


def validate_previous(s, db, i):
    f, d = s.formal[i], db.declarations[i]
    clients = f['legacy']['evaluation_entry']['clients']
    h = d['heldout']
    old_input = mark(dict(a_id=i, source=f['original_tree'],
                          clients={n: c['sha256'] for n, c in clients.items()}))
    heldout = mark(['behavior', i, h['clients'], f['environments'][0], h['profile'], h['lock']])
    req = [dict(slot=x['slot'], kind='target', binding=x['binding']) for x in f['configurations']]
    req.append(dict(slot='heldout', kind='semantic', binding=heldout))
    check(f['contract'] == mark(dict(schema=SCHEMA, a_id=i, group=f['group'], old=f['original_tree'],
                                      reference=f['reference_tree'], input=old_input, requirements=req)),
          'original L contract ' + i)


def observations(s, db):
    rows = []
    for i in s.l:
        validate_previous(s, db, i)
        for q in s.configs[i]:
            old, fix = (db.verify(q[k]) for k in ('old_evidence', 'candidate_evidence'))
            check(old['command'] == fix['command'] and old['miriflags'] == fix['miriflags'],
                  'paired execution ' + i)
            path = db.root / db.rows[q['candidate_evidence']]['受控路径']
            names = test_inventory(read(path / 'stdout'))
            check(names and len(names) == fix['tests']['passed'], 'missing target inventory ' + i)
            rows.append(dict(a_id=i, binding=q['binding'], count=len(names), inventory=mark(names),
                             recipe=mark([old['command'], old['miriflags'], old.get('rustflags', ''),
                                          q['environment'], q['profile'], q['client']])))
    return {'target_controls.jsonl': jsonlines(rows)}


def compile_suite(s):
    masks = ids(SCORING / 'masks.jsonl')
    held = ids(BEHAVIOR / 'heldout.jsonl')
    goal = ids(EVIDENCE / 'targets.jsonl', 'binding')
    tasks, mapping = [], []
    for i in s.all:
        t = s.formal[i]
        reference = t['candidate']['result_tree'] if t.get('candidate') else t['reference_tree']
        if i in s.a:
            active = s.old_suite[i]
            check(active['input'] == masks[i]['input'] and active['old'] == masks[i]['old'], 'A mask ' + i)
        else:
            req = [dict(kind='target', slot=goal[q['binding']]['slot'], binding=q['binding']) for q in s.configs[i]]
            req.append(dict(kind='semantic', slot='heldout', binding=held[i]['binding']))
            active = dict(schema=SCHEMA, a_id=i, group=t['group'], old=t['original_tree'], reference=reference,
                          input=masks[i]['input'], requirements=req)
            active['id'] = mark(active)
        expected = {(q['binding'], goal[q['binding']]['slot']) for q in s.configs[i]}
        check({(q['binding'], q['slot']) for q in active['requirements'] if q['kind'] == 'target'} == expected
              and active['group'] == t['group'] and
              [q['binding'] for q in active['requirements'] if q['kind'] == 'semantic'] == [held[i]['binding']],
              'active requirements ' + i)
        tasks.append(active)
        mapping.append(dict(a_id=i, group=t['group'], archived_contract=t['contract'], active_contract=active['id'],
                            consulted_tree=t['reference_tree'], verified_tree=reference,
                            revision=s.admitted[i]['repair']['revision'], input=active['input'],
                            heldout=held[i]['binding'], stage=s.admitted[i]['stage']))
    stamp = mark(sorted(t['id'] for t in tasks))
    check(sum(len(t['requirements']) for t in tasks) == 575 and
          sum(m['archived_contract'] == m['active_contract'] for m in mapping) == 90, 'fr-7 scope')
    return {'suite.json': packed(dict(schema=SCHEMA, suite=stamp, tasks=tasks)),
            'contracts.jsonl': jsonlines(mapping)}


def verify(s, controlled=None, create=False):
    projection.verify(s, controlled, create)
    if controlled:
        verify_files(SCORING, observations(s, Receipts(s, controlled)), create)
    checks = ids(SCORING / 'target_controls.jsonl', 'binding')
    check(set(checks) == {x['binding'] for i in s.l for x in s.configs[i]} and
          all(q['count'] > 0 for q in checks.values()), 'L observations')
    verify_files(SCORING, compile_suite(s), create)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controlled', type=Path)
    parser.add_argument('--create', action='store_true')
    args = parser.parse_args()
    verify(Snapshot(), args.controlled, args.create)
    print('fr-7 | 119 tasks | 456 target checks | 119 semantic checks')
