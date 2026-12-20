"""Audit the second, fresh-root build independently of the first pass/fail decisions."""
from datetime import datetime
from .baseline import private
from .calibration import compact
from .controls import BULK, PILOT, generate
from .review import review, CORRECTION
from ..common import (SCORING, check, digest, ids, index, jsonlines, load, mark,
                      packed, read, records, sha, verify_files)
from ..projection import project

PIN = '912ca741742f2c626f78644a199841e435cc7802f7b65a6a1606a20fa28b422b'


def replay_arm(prime, arm, folder=None):
    i, side = prime['a_id'], prime['side']
    n = len(prime['plan'])
    check(arm['schema'] == 'paired-rebuild-1' and arm['a_id'] == i and arm['side'] == side
          and arm['primary'] == sha(packed(prime)) and arm['compile_code'] == 0
          and digest(arm['binary']) and arm['compiled'] == prime['tree']
          and all(arm[k] == prime[k] for k in ('profile', 'client', 'manifest', 'lock'))
          and datetime.fromisoformat(prime['finished']) < datetime.fromisoformat(arm['started'])
          < datetime.fromisoformat(arm['finished']), 'rebuild identity ' + i)
    check([v['step'] for v in arm['runs']] == list(range(n, -1, -1)), 'expected reverse order ' + i)
    if folder:
        check(all(sha(read(folder / ('build.' + s))) == arm['build_' + s] for s in ('stdout', 'stderr')),
              'missing build evidence')
    for v in arm['runs']:
        step = v['step']
        scheduled = prime['observations'][step+2 if step else 0]
        check(all(v[k] == scheduled[k] for k in ('code', 'stdout', 'stderr')), 'second observation ' + i)
        if folder:
            stem = ('contrast-%d' % step) if step else 'normal'
            check(all(sha(read(folder / (stem + '.' + s))) == v[s] for s in ('stdout', 'stderr')),
                  'changed fresh streams ' + i)


def check_extra(root, proof):
    c = load(BULK / 'ownership.json')
    for side in ('old', 'reference'):
        after = proof[side]
        base = c[side]
        check(all(base[k] == after[k] for k in ('a_id', 'side', 'source', 'client', 'rule', 'manifest',
                                                'profile', 'lock', 'runs', 'build_code'))
              and digest(after['binary']) and datetime.fromisoformat(base['finish']) <
              datetime.fromisoformat(after['start']) < datetime.fromisoformat(after['finish']),
              'separate ownership rebuild')
        if root:
            folder = private(root) / 'independent/ownership' / side
            check(sha(read(folder / 'build.stderr')) == after['build_stderr'] and
                  all(sha(read(folder / (str(j) + '.' + s))) == item[s]
                      for j, item in enumerate(after['runs']) for s in ('stdout', 'stderr')),
                  'ownership output drift')
    if root:
        store = private(root)
        text = read(store / 'correction/A-089/source.rs')
        body = compact(text.split(b'fn main()', 1)[1])
        old = [compact(read(f)) for folder in ['prior', 'fr7'] for f in (store / 'ledger' / folder).glob('*/*.rs')]
        view, files, archive, raw = project(ids(SCORING / 'masks.jsonl')['A-089'])
        check(CORRECTION not in archive.values() and len(body) > 64
              and not any(body in source for source in old)
              and not any(body in compact(source) for source in list(files.values()) + list(raw.values())),
              'ownership test not isolated')


def verify(root=None, create=False):
    review(root)
    primary = index(generate(PILOT) + generate(BULK))
    if root:
        store = private(root) / 'independent'
        entries = [load(store / i / side / 'recheck.json') for i in sorted(primary) for side in ('old', 'reference')]
        extra = {side: load(store / 'ownership' / side / 'record.json') for side in ('old', 'reference')}
    else:
        entries = records(BULK / 'rebuild.jsonl')
        extra = load(BULK / 'ownership_rebuild.json')
    check([(x['a_id'], x['side']) for x in entries] ==
          [(i, side) for i in sorted(primary) for side in ('old', 'reference')], 'fresh endpoints')
    for arm in entries:
        i, side = arm['a_id'], arm['side']
        replay_arm(primary[i][side], arm, store / i / side if root else None)
    check_extra(root, extra)
    pin = mark([entries, extra])
    check(pin == PIN, 'rebuild pin')
    summary = dict(rebuild=pin, pairs=len(primary), native_builds=len(entries),
                   normal_replays=len(entries), contrast_replays=sum(len(x['runs'])-1 for x in entries),
                   additional_ownership_builds=2, additional_ownership_runs=8, mismatches=0,
                   method_trials=0)
    verify_files(BULK, {'rebuild.jsonl': jsonlines(entries), 'ownership_rebuild.json': packed(extra),
                        'recheck.json': packed(summary)}, create)
    return summary


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(verify(a.controlled, a.create))
