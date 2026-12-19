"""P5.136. Resolve real, nonempty ordinary checks from signed-off archival observations."""
from collections import Counter
from .common import (BEHAVIOR, REPAIR, Snapshot, check, csvbytes, digest, ids, index, jsonlines, load,
                     mark, read, records, sha, table, verify_files)
from .evidence import Receipts, receipt_index

CHANGES = {
    'L-007': 'separate_native_and_interpreter',
    'L-014': 'retain_and_correct',
    'L-015': 'retain_and_correct',
    'L-030': 'lock_as_written',
    'L-038': 'non_target_suite_members',
}


def a_controls():
    visible = index(table(REPAIR / 'P5.75/cases.csv'))
    selected = {}
    for x in table(REPAIR / 'P5.75/receipts.csv'):
        if x['selected'] == 'True':
            key = (x['a_id'], x['side'])
            check(key not in selected and x['outcome'] == 'match', 'semantic selection')
            selected[key] = x
    return visible, selected


def a_component(i, root, visible, selected):
    v = visible[i]
    rev = v['revision']
    directory = root / 'repair-evaluation/semantic'
    contract = index(load(directory / ('approved-' + rev + '.json')))[i]
    check(mark([contract, [v['old_receipt'], v['reference_receipt']]]) == v['semantic'], 'A semantic ' + i)
    for side in ('old', 'reference'):
        arm = selected[i, side]
        path = directory / 'runs' / rev / i / side
        doc = load(path / 'result.json')
        meta = doc['data']
        check(sha(read(path / 'result.json')) == v[side + '_receipt'] == arm['receipt']
              and all(meta[k] == arm[k] for k in ('a_id', 'side', 'archive', 'source_tree', 'lock',
                                                  'environment', 'profile', 'manifest', 'outcome'))
              and meta['round'] == rev and meta['contract'] == mark(contract)
              and meta['client'] == contract['client'] and sha(read(path / 'Cargo.lock')) == meta['lock']
              and sha(read(path / 'Cargo.toml')) == meta['manifest']
              and contract['expected'] == meta['observed'] == meta['expected'] == doc['logs']['run']['stdout'],
              'A semantic control ' + i)
        for step in ('metadata', 'check', 'run'):
            log = doc['logs'][step]
            check(log['code'] == 0 and all(sha(read(path / (step + '.' + stream))) == log[stream]
                                           for stream in ('stdout', 'stderr')), 'A stream ' + i)
    arm = selected[i, 'old']
    return dict(mode='exact_stdout', client=contract['client'], profile=arm['profile'],
                environment=arm['environment'], lock=arm['lock'], expected=contract['expected'],
                old=v['old_receipt'], reference=v['reference_receipt'], semantic=v['semantic'])


def legacy_parts(db, i):
    d, f = db.declarations[i], db.s.formal[i]
    declaration = d['heldout']
    clients = f['legacy']['evaluation_entry']['clients']
    parts = []

    def add(name, profile, kind='preserve'):
        embedded = name is None
        if embedded:
            check(i == 'L-038', 'suite selector scope')
            meta, = [v for v in clients.values() if v['authorisation'] == 'crate_test']
            goal = sha(meta['source']['test'].encode())
            client = mark(['non_target_suite', i, f['original_tree'], goal])
            target = 'suite'
        else:
            meta = clients[name]
            client = meta['sha256']
            check(client == declaration['clients'][name] and meta['role'] == 'normal'
                  and client == sha(read(db.directory / 'projects' / i / 'client/tests' / name)), 'client ' + i)
            target = name[:-3]
        old, fix = [db.get(i, arm, target, profile) for arm in ('old', d['fix'])]
        check(old['tree'] == f['original_tree'] and fix['tree'] == f['candidate']['result_tree']
              and old['environment'] == fix['environment'] == f['environments'][0]
              and old['miriflags'] == fix['miriflags'] and old.get('rustflags', '') == fix.get('rustflags', '')
              and old['command'] == fix['command'], 'control identity ' + i)
        for r in (old, fix):
            ctx = ('subject' if embedded else 'client') + ('_cmp' if r['arm'] == 'cmp' else '')
            base_lock = f['legacy']['evaluation_entry']['inputs'][ctx]
            actual = f['legacy'].get('profile_inputs', {}).get(ctx, {}).get('lock', base_lock)
            check(r['lock'] == base_lock and r.get('lock_written', r['lock']) == actual
                  and (embedded or r['clients'][name] == client), 'control lock or client ' + i)
        correct = kind == 'correct'
        check(old['status'] == ('ub' if correct else 'pass') and (not correct or i in ('L-014', 'L-015')),
              'ordinary baseline ' + i)
        for r in ([fix] if correct else [old, fix]):
            check(r['status'] == 'pass' and r['exit_code'] == 0 and r['tests']['failed'] == 0
                  and r['tests']['passed'] == len(r['passed_names']) > 0, 'no complete ordinary output ' + i)
        names = list(fix['passed_names'])
        check(correct or names == old['passed_names'], 'different test inventory ' + i)
        if embedded:
            check(names.count(goal) == 1 and len(names) == len(set(names)) == 5, 'L-038 suite')
            names.remove(goal)  # the other four tests alone form this semantic observation
        else:
            check(len(names) == len(meta['tests']) > 0, 'ordinary coverage ' + i)
        item = dict(mode='suite_subset' if embedded else 'test_set', rule=kind, client=client,
                    profile=profile, environment=old['environment'], lock=old.get('lock_written', old['lock']),
                    registered_lock=old['lock'], expected=mark(names), count=len(names),
                    old=old['receipt'], reference=fix['receipt'], old_status=old['status'],
                    configuration=mark([old['miriflags'], old.get('rustflags', '')]))
        if embedded:
            item['exclude'] = goal
        parts.append(item)

    for name in sorted(declaration['clients']):
        profile = declaration['profile']
        if i == 'L-007':
            profile = 'release-native' if name == 'l007_members.rs' else profile + '-iso'
        if (i, name) in (('L-014', 'b103_owner.rs'), ('L-015', 'l015_normal.rs')):
            add(name, 'release-native')
            add(name, profile, 'correct')
        else:
            add(name, profile)
    if i == 'L-038':
        check(not declaration['clients'], 'unexpected embedded clients')
        add(None, 'release-native')
    if i == 'L-030':
        original = read(db.directory / 'inputs' / i / 'client/Cargo.lock')
        check(declaration['lock'] == sha(original) == parts[0]['registered_lock'] and
              sha(original.replace(b'version = 4\n', b'version = 3\n', 1)) == parts[0]['lock']
              != declaration['lock'], 'lock format transition')
    return parts


def binding(i, parts):
    if i.startswith('A-'):
        part, = parts
        return mark(['behavior', i, part['semantic'], part['environment'], part['profile'], part['lock']])
    return mark(['fr-7/behavior', i, parts])


def build(s, root):
    visible, selected = a_controls()
    db = Receipts(s, root)
    rows = []
    for i in s.all:
        parts = [a_component(i, root, visible, selected)] if i in s.a else legacy_parts(db, i)
        rows.append(dict(a_id=i, binding=binding(i, parts), parts=parts, decision=CHANGES.get(i, 'confirmed')))
    return {'heldout.jsonl': jsonlines(rows)}


def validate(s):
    h = ids(BEHAVIOR / 'heldout.jsonl')
    check(sorted(h) == s.all and len(index(list(h.values()), 'binding')) == 119, 'semantic set')
    visible, selected = a_controls()
    live = receipt_index(s)[1]
    overview = []
    for i, row in h.items():
        parts = row['parts']
        check(parts and binding(i, parts) == row['binding'] and row['decision'] == CHANGES.get(i, 'confirmed')
              and all(digest(p[k]) for p in parts for k in ('old', 'reference', 'lock', 'client',
                                                            'environment', 'expected')), 'semantic binding ' + i)
        if i in s.a:
            p, = parts
            req, = [q for q in s.old_suite[i]['requirements'] if q['kind'] == 'semantic']
            check(req['binding'] == row['binding'] and p['mode'] == 'exact_stdout'
                  and all(p[k] == selected[i, 'old'][k] for k in ('environment', 'lock', 'profile'))
                  and p['semantic'] == visible[i]['semantic']
                  and all(p[k] == selected[i, k]['receipt'] for k in ('old', 'reference')), 'A control ' + i)
        else:
            check(any(p['rule'] == 'preserve' for p in parts) and
                  len(set(mark(p) for p in parts)) == len(parts), 'no independent check ' + i)
            for p in parts:
                left, right = live[p['old']], live[p['reference']]
                check(left['编号'] == right['编号'] == i and left['端'] == 'old'
                      and left['状态'] == p['old_status'] == ('pass' if p['rule'] == 'preserve' else 'ub')
                      and p['profile'] == left['配置'] == right['配置'] and p['environment'] ==
                      left['环境'] == right['环境'] and left['目标'] == right['目标']
                      and left['源码树'] == s.formal[i]['original_tree']
                      and right['源码树'] == s.formal[i]['candidate']['result_tree']
                      and right['状态'] == 'pass' and 0 < p['count'] <= int(right['通过'])
                      and left['锁'] == p['registered_lock'], 'unbound ordinary check ' + i)
                if p['mode'] == 'suite_subset':
                    check(i == 'L-038' and p['count'] == 4 and digest(p['exclude']), 'independent suite')
                else:
                    check(p['mode'] == 'test_set' and p['client'] not in
                          {q['client'] for q in s.configs[i]}, 'semantic overlaps target ' + i)
        overview.append(dict(a_id=i, decision=row['decision'], components=len(parts),
                             preserve=sum(p.get('rule', 'preserve') == 'preserve' for p in parts),
                             correct=sum(p.get('rule') == 'correct' for p in parts), binding=row['binding']))
    check(sum(v['components'] for v in overview) == 124 and sum(v['correct'] for v in overview) == 2,
          'semantic component census')
    return {'coverage.csv': csvbytes(overview)}


def verify(s, root=None, create=False):
    if root:
        verify_files(BEHAVIOR, build(s, root.resolve()), create)
    verify_files(BEHAVIOR, validate(s), create)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled', type=Path)
    ap.add_argument('--create', action='store_true')
    args = ap.parse_args()
    verify(Snapshot(), args.controlled, args.create)
    print('119 semantic bindings, 124 required components, 0 model executions')
