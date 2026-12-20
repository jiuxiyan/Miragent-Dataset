"""Rebuild the native normal checks from evaluator-owned receipts. Never run crate code."""
from collections import Counter
from datetime import datetime
import re

from ..common import (DELIVERY, RW, check, digest, ids, index, jsonlines, load, mark, packed,
                      read, records, sha, verify_files)
from .baseline import BASELINE, freeze, private
from .design import design

PILOT = RW / 'P5.142'
BULK = RW / 'P5.144'
SCHEMA = 'native-normal-v1'
TEMPLATE = 'e4f1f2e1cff681b82174ee391001d4fe7136d0af21ed5f255da1ce10f51aa2e3'
PINS = {'P5.142': 'a8f58640cb8eb6e77c3c4ff6cc3cf5b0c7b42bcf7300bb541b4ed46aa6c7325e', 'P5.144': '2e06615b763a005e10ebe77f729913de61e4499a016cb68e9f6ad541cbc90b83'}
EMPTY = sha(b'')


def selected(wave):
    sources = ids(BASELINE / 'sources.jsonl')
    check(wave in (PILOT, BULK), 'unknown supplement')
    return [i for i, row in sources.items() if row['batch'].startswith('1') == (wave == PILOT)]


def receipt_bytes(folder, name, log):
    streams = tuple(read(folder / (name + '.' + stream)) for stream in ('stdout', 'stderr'))
    check([log['stdout'], log['stderr']] == list(map(sha, streams)), 'stream mismatch ' + name)
    return streams


def transcript(rc, out, err, count, negative=0, positive=None):
    """Require measured values, ordered checkpoints and an attributable, isolated contrast."""
    check(type(rc) is int and type(count) is int and 0 < count <= 8 and type(negative) is int
          and 0 <= negative <= count, 'invalid comparison arguments')
    if not negative:
        lines = out.splitlines(keepends=True)
        check(rc == 0 and not err and len(lines) == count and
              all(re.fullmatch(rb'ok\t%d\t[^\r\n\t]+\n' % n, line) for n, line in enumerate(lines, 1)),
              'incomplete normal observations')
        return lines
    check(positive and len(positive) == count and rc == 71 and out == b''.join(positive[:negative-1])
          and re.fullmatch(rb'mismatch\t%d\t[^\r\n\t]+\n' % negative, err)
          and err.split(b'\t', 2)[2] != positive[negative-1].split(b'\t', 2)[2],
          'unattributed or equal substitution')
    return err


def plan_identity(i, checks, client, body, template=TEMPLATE):
    return dict(a_id=i, client=client, template=template, source=body, checks=checks, cases=len(checks))


def arm(root, i, side, t, plan):
    folder = root / 'receipts' / i / side
    receipt = load(folder / 'receipt.json')
    count = len(plan['checks'])
    env = receipt['profile']
    check(digest(env), 'bad environment id')
    profile = load(root / 'ledger/env' / (env + '.json'))
    check(mark(profile) == env and profile['network'] == 'denied' and profile['runtime'] == 'empty-scratch'
          and profile['profile'] == 'native-dev' and all(digest(v) for v in profile['tools'].values()),
          'environment mismatch ' + i)
    check(receipt['lock'] == sha(read(folder / 'Cargo.lock')) and
          receipt['manifest'] == sha(read(folder / 'Cargo.toml')) and
          b'../subject' in read(folder / 'Cargo.toml'), 'build inputs ' + i)
    receipt_bytes(folder, 'build', receipt['build'])
    positive = None
    for ix, log in enumerate(receipt['observations']):
        out, err = receipt_bytes(folder, role(ix), log)
        if ix < 3:
            lines = transcript(log['code'], out, err, count)
            check(positive in (None, lines), 'unstable result ' + i)
            positive = lines
        else:
            transcript(log['code'], out, err, count, ix-2, positive)
    check(packed(receipt) == read(folder / 'receipt.json'), 'noncanonical receipt')
    return receipt


def role(ix):
    return 'positive-%d' % (ix+1) if ix < 3 else 'negative-%d' % (ix-2)


def validate_arm(r, side, t, plan):
    i = t['a_id']
    expected = t['original_tree' if side == 'old' else 'verified_tree']
    check(set(r) == set('schema a_id side tree after_tree reference client plan profile lock manifest binary '
                        'registry build observations started finished'.split()) and
          r['schema'] == SCHEMA and r['a_id'] == i and r['side'] == side and
          r['tree'] == r['after_tree'] == expected and r['reference'] == t['verified_tree'] and
          r['client'] == plan['client'] and r['plan'] == plan['checks'] and
          all(digest(r[k]) for k in ('profile', 'lock', 'manifest', 'registry', 'binary')) and
          datetime.fromisoformat(r['started']) < datetime.fromisoformat(r['finished']), 'wrong control ' + i)
    build = r['build']
    keys = {'code', 'stdout', 'stderr', 'arguments'}
    check(set(build) == keys and type(build['code']) is int and build['code'] == 0
          and build['arguments'][:4] == ['build', '--frozen', '--quiet', '--bin']
          and all(digest(build[k]) for k in ('stdout', 'stderr')), 'bad build ' + i)
    runs = r['observations']
    check(len(runs) == 3 + len(plan['checks']), 'missing observation ' + i)
    for j, x in enumerate(runs):
        check(set(x) == keys | {'role'} and type(x['code']) is int and x['role'] == role(j)
              and digest(x['stdout']) and digest(x['stderr']), 'malformed observation ' + i)
        if j < 3:
            check(x['arguments'] == [] and x['code'] == 0 and x['stderr'] == EMPTY
                  and x['stdout'] == runs[0]['stdout'] != EMPTY, 'unstable positive ' + i)
        else:
            check(x['arguments'] == [str(j-2)] and x['code'] == 71 and x['stderr'] != EMPTY
                  and (x['stdout'] == EMPTY) == (j == 3), 'bad substitution ' + i)
    check(len({x['stderr'] for x in runs[3:]}) == len(plan['checks']), 'duplicate rejection ' + i)


def validate_pair(t, checks, row, template=TEMPLATE):
    i = t['a_id']
    plan = row['client_plan']
    check(set(row) == {'a_id', 'client_plan', 'old', 'reference'} and row['a_id'] == i
          and digest(plan['source']) and digest(plan['client'])
          and plan == plan_identity(i, checks, plan['client'], plan['source'], template), 'bad client ' + i)
    for side in ('old', 'reference'):
        validate_arm(row[side], side, t, plan)
    check(row['old']['profile'] == row['reference']['profile']
          and row['old']['observations'] == row['reference']['observations'], 'paired result mismatch ' + i)


def read_pair(root, i, task, checks):
    store = private(root)
    template = read(store / 'plans/check.rs')
    body = read(store / 'source' / (i + '.rs'))
    source = read(store / 'fixtures' / i / 'main.rs')
    plan = load(store / 'plans/clients' / (i + '.json'))
    check(sha(template) == TEMPLATE and template + b'\n' + body == source
          and plan == plan_identity(i, checks, sha(source), sha(body))
          and [int(n) for n in re.findall(rb'(?m)^\s*observe!\(\s*([0-9]+)\s*,', body)]
          == list(range(1, len(checks)+1)), 'unbound assertions ' + i)
    return dict(a_id=i, client_plan=plan, old=arm(store, i, 'old', task, plan),
                reference=arm(store, i, 'reference', task, plan))



def review_exception(root=None):
    record = load(PILOT / 'exception.json')
    check(mark(record) == '141eaa4e70136cae6b9d47325227b4d7c99ed0d2493a2058cd910811154ae2ca',
          'calibration exception changed')
    if root:
        for item in record['endpoints']:
            folder = private(root) / 'internal/calibration/L-054/combined-edits' / item['side']
            check(sha(read(folder / 'client.rs')) == item['client'] and
                  all(sha(read(folder / 'logs' / name)) == h for name, h in item['logs'].items()) and
                  read(folder / 'logs/positive-1.stderr').startswith(b'mismatch\t1\t'),
                  'missing calibration exception')
    return record


def generate(stage, root=None, create=False):
    freeze(root)
    review_exception(root)
    tasks = ids(DELIVERY / 'tasks.jsonl')
    group = selected(stage)
    protocol = design(root)
    checks = {i: [x['check'] for x in protocol if x['a_id'] == i] for i in group}
    pairs = []
    if not root:
        pairs = records(stage / 'controls.jsonl')
        check([x['a_id'] for x in pairs] == group, 'missing or reordered pairs')
    for pos, i in enumerate(group):
        if root:
            pairs.append(read_pair(root, i, tasks[i], checks[i]))
        validate_pair(tasks[i], checks[i], pairs[pos])
    count = sum(map(len, checks.values()))
    summary = dict(stage=stage.name, tasks=len(group), goals=count,
                   configurations=sum(tasks[i]['configurations'] for i in group),
                   clients=len({r['client_plan']['client'] for r in pairs}),
                   endpoint_builds=len(pairs)*2, positive_processes=len(pairs)*6, contrasts=count*2,
                   matched_pairs=len(pairs), trials=0, control_set=mark(pairs))
    check(summary['clients'] == len(group) and
          (len(group), count, summary['configurations']) == ((10, 15, 52) if stage == PILOT else (109, 157, 404)),
          'cohort size')
    check(summary['control_set'] == PINS[stage.name], 'control set pin')
    verify_files(stage, {'controls.jsonl': jsonlines(pairs), 'summary.json': packed(summary)}, create)
    return pairs


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('stage', choices=('pilot', 'bulk'))
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(mark(generate(PILOT if a.stage == 'pilot' else BULK, a.controlled, a.create)))
