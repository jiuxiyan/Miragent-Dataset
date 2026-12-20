"""P5.135. Keep dated observations immutable. Resolve the one re-recorded supporting run."""
import re
from collections import Counter

from .common import (RW, RR, EVIDENCE, Snapshot, check, csvbytes, digest, index, jsonlines,
                     load, mark, packed, read, records, sha, table, verify_files)

OLD = 'eb96d36c9f1c4d4f1247f3321e0b7b6aedd40fd730e4994ec4d147d20a1d3598'
NEW = '7c3971178216f1fd783392cfbe815b9db301623534c94450025f6eae6e30d1f4'


def receipt_index(s):
    archive, latest, source = {}, {}, {}
    for n in range(128, 135):
        for line, row in enumerate(table(RW / ('P5.%d' % n) / 'receipts.zh.csv'), 2):
            h, path = row['回执'], row['受控路径']
            check(digest(h) and archive.get(h, row) == row, 'conflicting receipt ' + h)
            parts = path.split('/')
            check(len(parts) == 7 and parts[:2] == ['legacy46', 'receipts'] and
                  all(p not in ('', '.', '..') and '\\' not in p for p in parts)
                  and parts[3:5] == [row['编号'], row['端']] and parts[6] == row['配置']
                  and (parts[5] == row['目标'] or (parts[3], parts[5], row['目标']) ==
                       ('L-014', 'suite_all_features', 'suite')), 'receipt route')
            if latest.get(path, h) != h:
                check((latest[path], h) == (OLD, NEW) and n == 134 and row['编号'] == 'L-032'
                      and row['端'] == 'old' and row['状态'] == 'pass' and
                      {k for k in row if row[k] != archive[OLD][k]} == {'回执', 'stderr'}, 'unexpected rerun')
            source[h] = (n, line)
            latest[path] = h
            archive[h] = row
    live = {h: archive[h] for h in latest.values()}
    check(len(archive) == 3064 and len(live) == 3063 and archive.keys() - live.keys() == {OLD}
          and OLD in s.formal['L-032']['legacy']['supporting'], 'receipt census')
    for row in s.reqs:
        if row['a_id'] in s.l:
            for key in ('old_evidence', 'candidate_evidence'):
                check(row[key] in live, 'no substitutions on formal checks')
    return archive, live, source


def resolved(h):
    return NEW if h == OLD else h


def public(s):
    archive, live, source = receipt_index(s)
    correction = dict(a_id='L-032', role='supporting_only', old=OLD, current=NEW,
                      old_stderr=archive[OLD]['stderr'], current_stderr=live[NEW]['stderr'],
                      stdout=live[NEW]['stdout'], result='pass', original_bytes_available=False,
                      previous=source[OLD], replacement=source[NEW], changed_formal_bindings=0)
    lookup = [dict(a_id=v['编号'], digest=h, phase='P5.%d' % source[h][0], line=source[h][1],
                   status=v['状态'], arm=v['端']) for h, v in sorted(live.items())]
    support = []
    for i in s.l:
        legacy = s.formal[i]['legacy']
        row = dict(a_id=i)
        for field in ('supporting', 'comparison'):
            row[field] = sorted(resolved(h) for h in legacy[field])
            check(len(set(row[field])) == len(legacy[field]) and
                  all(live[h]['编号'] == i for h in row[field]), 'supporting receipts ' + i)
        support.append(row)
    links = index([r for r in records(RR / 'links.jsonl') if r['a_id'] in s.a], 'binding')
    a_runs = index(records(RR / 'receipts.jsonl'), 'receipt')
    goals, revisions = [], []
    for i in s.all:
        t = s.formal[i]
        if i in s.a:
            req = index([x for x in s.old_suite[i]['requirements'] if x['kind'] == 'target'], 'binding')
        else:
            req = index(t['configurations'], 'binding')
        check(req.keys() == {r['binding'] for r in s.configs[i]}, 'target set ' + i)
        for r in s.configs[i]:
            b = r['binding']
            check(r['result'] in ('pass', 'historical_pass'), 'incomplete reference')
            old, fixed = r['old_evidence'], r['candidate_evidence']
            out = dict(a_id=i, binding=b, slot=req[b]['slot'], client=r['client'], profile=r['profile'],
                       selector=r['selector'], original=old, candidate=fixed or None,
                       environment=r['environment'] or None, lock=None)
            if i in s.a:
                link = links[b]
                check(all(r[k] == link[k] for k in ('a_id', 'profile', 'client', 'contract', 'selector',
                                                    'old_evidence', 'result', 'environment'))
                      and link['slot'] == out['slot'], 'A evidence ' + i)
                if fixed:
                    current = index(t['configurations'], 'binding')[b]['receipt']
                    revision = t['candidate']['revision']
                    check(current == link['run_receipt'] and revision == link['revision']
                          and all(a_runs[h]['a_id'] == i for h in (current, fixed)), 'A revision ' + i)
                    if current != fixed:
                        revisions.append(dict(a_id=i, binding=b, frozen_revision=r['revision'],
                                              frozen_receipt=fixed, active_revision=revision, active_receipt=current))
                    out['candidate'] = current
                out['basis'] = link['evidence']
                check(bool(fixed) == (out['basis'] != 'historical_record'), 'historical basis')
            else:
                out['basis'] = 'controlled_receipt'
                check(t['original_evidence'][b] == old and req[b]['receipt'] == fixed
                      and all(r[k] == req[b][k] for k in ('client', 'selector', 'profile', 'result'))
                      and r['revision'] == t['candidate']['revision'], 'legacy evidence ' + i)
                left, right = live[old], live[fixed]
                check(left['端'] == 'old' and left['状态'] == 'ub' and right['状态'] == 'pass'
                      and right['退出码'] == '0' and int(right['通过']) > 0 and right['失败'] == '0'
                      and left['源码树'] == t['original_tree'] and right['源码树'] == t['candidate']['result_tree']
                      and left['编号'] == i and left['配置'] == r['profile'] and left['环境'] == r['environment']
                      and all(left[k] == right[k] for k in ('编号', '目标', '配置', '环境', 'Miri参数', 'RUSTFLAGS'))
                      and out['slot'] == left['目标'] + '/' + r['profile'], 'unpaired ' + i)
                ctx = 'subject' if i == 'L-038' else 'client'
                legacy = t['legacy']
                check(left['锁'] == legacy['evaluation_entry']['inputs'][ctx], 'original lock ' + i)
                out['lock'] = legacy.get('profile_inputs', {}).get(ctx, {}).get('lock', left['锁'])
            out['revision'] = s.admitted[i]['repair']['revision']
            goals.append(out)
    check(Counter(r['a_id'] for r in revisions) == {'A-029': 2, 'A-033': 1, 'A-036': 4}, 'A corrections')
    check(Counter(g['basis'] for g in goals) ==
          dict(controlled_receipt=231, compat_inline=2, historical_record=223), 'evidence classes')
    check(len({g[k] for g in goals if g['a_id'] in s.l for k in ('original', 'candidate')}) == 400,
          'reused legacy target receipt')
    return {'supersessions.jsonl': jsonlines([correction]), 'receipts.csv': csvbytes(lookup),
            'revisions.jsonl': jsonlines(revisions),
            'auxiliary.jsonl': jsonlines(support), 'targets.jsonl': jsonlines(goals)}


def passed_names(stdout):
    # Preserve multiplicities. Identical test names may occur in different binaries.
    names = re.findall(rb'(?m)^test (.+?) \.\.\. ok[ \t]*\r?$', stdout)
    # rustdoc includes the source line, which moves when a repair inserts lines.
    return sorted(sha(re.sub(rb' \(line \d+\)$', b'', x)) for x in names)


class Receipts:
    def __init__(self, s, root):
        self.root = root.resolve()
        self.directory = self.root / 'legacy46'
        self.s = s
        self.rows = receipt_index(s)[1]
        self.paths = {x['受控路径']: h for h, x in self.rows.items()}
        self.declarations = {i: load(self.directory / 'admissions' / (i + '.json')) for i in s.l}

    def get(self, i, arm, name, config):
        path = 'legacy46/receipts/%s/%s/%s/%s/%s' % (self.s.admitted[i]['stage'], i, arm, name, config)
        return self.verify(self.paths[path])

    def verify(self, h):
        row = self.rows[h]
        directory = self.root / row['受控路径']
        r = load(directory / 'result.json')
        check(r.pop('receipt') == h == mark(r), 'receipt hash ' + h)
        for col, attr in [('编号','a_id'), ('端','arm'), ('目标','target'), ('配置','config'),
                          ('状态','status'), ('退出码','exit_code'), ('源码树','tree'),
                          ('环境','environment'), ('锁','lock')]:
            check(str(r[attr]) == row[col], 'receipt metadata ' + col + ' ' + h)
        for name in ('stdout', 'stderr'):
            data = read(directory / name)
            check(sha(data) == r[name + '_sha256'] == row[name], 'stream ' + h)
            if name == 'stdout':
                r['passed_names'] = passed_names(data)
        r['receipt'] = h
        return r

    def audit(self):
        by_digest = {sha(read(p)): p.stem for p in (self.directory / 'evidence').glob('P5.*/L-*.json')}
        bound = {i: r['evidence'] for i, r in self.s.status.items() if r['evidence']}
        check(len(bound) == 46 and all(by_digest[v] == i for i, v in bound.items()), '46 decisions')
        for h in self.rows:
            self.verify(h)
        for i in self.s.l:
            t, d = self.s.formal[i], self.declarations[i]
            bundle = self.directory / 'evidence' / d['stage'] / (i + '.json')
            check(sha(read(bundle)) == bound[i] and load(bundle)['declaration'] == d
                  and d['stage'] == t['stage'] and d['a_id'] == i, 'declaration ' + i)
            expected = {(target['goal'], profile) for target in d['targets'] for profile in target['configs']}
            check(expected == {tuple(x['slot'].rsplit('/', 1)) for x in t['configurations']},
                  'undeclared target ' + i)
            for row in self.s.configs[i]:
                for field, side in [('old_evidence', 'old'), ('candidate_evidence', d['fix'])]:
                    h = row[field]
                    rec = self.verify(h)
                    ctx = ('client' if rec['clients'] else 'subject') + ('_cmp' if side == 'cmp' else '')
                    actual = rec.get('lock_written', rec['lock'])
                    check(rec['arm'] == side and rec['stage'] == t['stage']
                          and rec['lock'] == t['legacy']['evaluation_entry']['inputs'][ctx]
                          and actual == t['legacy'].get('profile_inputs', {}).get(ctx, {}).get('lock', rec['lock'])
                          and (row['client'] in rec['clients'].values() or (i == 'L-038' and not rec['clients'])),
                          'target source or actual lock ' + i)


def ordinary(store):
    rows = []
    for i, d in sorted(store.declarations.items()):
        comparisons = []
        # L-014 has an incomplete original run. Its frozen comparison was the published release.
        before = 'cmp' if i == 'L-014' else 'old'
        for config in d['suite']['configs']:
            if '-native' not in config:
                continue
            left, right = [store.get(i, arm, 'suite', config) for arm in (before, d['fix'])]
            a, b = Counter(left['passed_names']), Counter(right['passed_names'])
            check(right['status'] == 'pass' and right['tests']['passed'] == sum(b.values()) and not a - b,
                  'lost ordinary test ' + i)
            check(left['status'] == 'pass' or i == 'L-030', 'incomplete baseline ' + i)
            status = 'empty' if not b else 'matched' if a == b else 'extended'
            comparisons.append(dict(profile=config, before=left['receipt'], after=right['receipt'],
                                    result=status, previous_passed=sum(a.values()), now_passed=sum(b.values()),
                                    baseline_completed=left['status'] == 'pass', retained=mark(sorted(a.elements()))))
        kinds = {x['result'] for x in comparisons}
        check(not comparisons or len(kinds) == 1, 'suite profiles disagree ' + i)
        result = comparisons[0]['result'] if comparisons else 'unregistered'
        check(result not in ('empty', 'unregistered') or d['normal'], 'no normal behavior check ' + i)
        rows.append(dict(a_id=i, historical=store.s.admitted[i]['ordinary']['frozen'], baseline=before,
                         result=result, comparisons=comparisons, normal_clients=len(d['normal'])))
    return {'ordinary.jsonl': jsonlines(rows)}


def verify(s, root=None, create=False):
    verify_files(EVIDENCE, public(s), create)
    if root:
        store = Receipts(s, root)
        store.audit()
        verify_files(EVIDENCE, ordinary(store), create)
    observed = index(records(EVIDENCE / 'ordinary.jsonl'))
    check(sorted(observed) == s.l and {i for i, v in observed.items() if v['result'] == 'empty'} ==
          {'L-032', 'L-047', 'L-053', 'L-057'} and observed['L-005']['result'] == 'unregistered',
          'ordinary scope')
    return Counter(x['result'] for x in observed.values())


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controlled', type=Path)
    parser.add_argument('--create', action='store_true')
    args = parser.parse_args()
    print(verify(Snapshot(), args.controlled, args.create))
