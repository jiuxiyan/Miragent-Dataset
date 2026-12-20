"""Separate boundary observations from one-sided diagnostics. Never credit the latter."""
from .baseline import private
from .controls import (BULK, PILOT, TEMPLATE, arm, generate, plan_identity, validate_arm, validate_pair)
from .calibration import scan
from .design import design
from .rebuild import replay_arm
from .review import CORRECTION, review
from ..common import DELIVERY, check, digest, ids, index, jsonlines, load, mark, packed, read, records, sha, verify_files

ADAPTER = 'f222358bab23dec76f506cac6133758744cf6f814475e2084897fd064c9e4de6'
FROZEN = '2e6c16ea3ced83636d0545be935cf3a39026ae013db5aa0699c99129217f09c5'
BOUNDARIES = {
    'A-005': ([1], '同一读取器在可重试错误后仍可读取先前缓存。未规定失败区的重试结果。'),
    'A-089': ([1], '对预先已初始化的固定长度整数数组，比较分段写入后的全部元素。'),
    'A-090': ([1], '空句柄克隆、两个独立导出的所有者存续和释放。未在原版复制活跃外部句柄。'),
    'A-116': ([1, 3], '在预留、对齐、连续且独占的同一内存区内扩容，核对增加量与占用守恒。'),
    'L-030': ([1], '用非空队列的单位元素检查连续尾弹出和余量。实际载荷的尾值另在主检查中读取。'),
    'L-060': ([1], '从每项包含一个指针的合法结构列表读取同构文本视图，逐项核对。'),
    'L-061': ([1], '核对合法变长数组封装的头部计数、条目顺序和剩余输入。')
}
DIAGNOSTICS = ('A-001', 'A-037', 'L-005')
REVIEWED = ('A-089', 'A-090', 'A-116', 'L-061')


def extras(stage, tasks, root, order, specs):
    directory = private(root) / stage
    template = read(directory / 'plans/check.rs')
    selected = []
    for i in order:
        plan = load(directory / 'plans/clients' / (i + '.json'))
        body = read(directory / 'source' / (i + '.rs'))
        code = read(directory / 'fixtures' / i / 'main.rs')
        check(sha(template) == (ADAPTER if stage == 'focus' else TEMPLATE)
              and template + b'\n' + body == code
              and (b'unsafe' in body) == (i in REVIEWED)
              and plan == plan_identity(i, specs[i], sha(code), sha(body), sha(template)), 'extra client ' + i)
        row = dict(a_id=i, client_plan=plan)
        reruns = {}
        for side in (['old', 'reference'] if stage == 'focus' else ['reference']):
            row[side] = arm(directory, i, side, tasks[i], plan)
            folder = directory / 'independent' / i / side
            reruns[side] = load(folder / 'recheck.json')
            replay_arm(row[side], reruns[side], folder)
        selected.append(dict(a_id=i, evidence=row, rebuild=reruns))
    scans = scan(root, [x['evidence'] for x in selected], stage)
    for x in selected:
        x['isolation'] = scans[x['a_id']]
    return selected


def verify(root=None, create=False):
    review(root)
    tasks = ids(DELIVERY / 'tasks.jsonl')
    primary = index(generate(PILOT) + generate(BULK))
    program = design(root)
    previous = ids(BULK / 'initial.jsonl')
    clients = {v['client_plan']['client'] for v in primary.values()} | {CORRECTION}
    site_ids = {h for v in records(BULK / 'isolation.jsonl') for h in v['sites']}
    # The shared key here is the catalog goal. Every additional comparison has its own program and site.
    result = {}
    for stage in ('focus', 'reference_only'):
        focus = stage == 'focus'
        order = list(BOUNDARIES) if focus else list(DIAGNOSTICS)
        specs = {i: [q['check'] for q in program if q['a_id'] == i
                     and (not focus or q['ordinal'] in BOUNDARIES[i][0])] for i in order}
        name = stage + '.jsonl'
        items = extras(stage, tasks, root, order, specs) if root else records(BULK / name)
        check([x['a_id'] for x in items] == order, 'boundary checks')
        for x in items:
            i, row, iso = x['a_id'], x['evidence'], x['isolation']
            p = row['client_plan']
            check(i == iso['a_id'] == row['a_id'] and p['client'] == iso['client']
                  and p['client'] not in clients and len(iso['sites']) == len(specs[i])
                  and iso['projection'] == tasks[i]['visible_sha256']
                  and all(digest(h) for h in iso['sites']), 'boundary isolation ' + i)
            clients.add(p['client'])
            if focus:
                validate_pair(tasks[i], specs[i], row, ADAPTER)
                check(not set(iso['sites']).intersection(site_ids), 'shared observation site ' + i)
                site_ids.update(iso['sites'])
                x['scope'] = BOUNDARIES[i][1]
            else:
                check('old' not in row and p == plan_identity(i, specs[i], p['client'], p['source'])
                      and p['client'] == previous[i]['endpoints'][1]['client'], 'not a reference diagnostic')
                validate_arm(row['reference'], 'reference', tasks[i], p)
                x['scope'] = '仅限参考端诊断，不纳入必过项。'
            for side in (['old', 'reference'] if focus else ['reference']):
                check(all(row[side][k] == primary[i][side][k] for k in ('tree', 'profile', 'manifest', 'lock')),
                      'different endpoint context ' + i)
                replay_arm(row[side], x['rebuild'][side])
        result[name] = jsonlines(items)
    check(len(clients) == 130 and len(site_ids) == 180, 'supplement census')
    summary = dict(paired_additions=7, paired_observations=8, positive_processes=42, contrasts=16,
                   correction_additions=1, reference_diagnostics=3, diagnostic_goals=4,
                   reviewed_adapters=list(REVIEWED), method_trials=0,
                   seal=mark({name: sha(v) for name, v in result.items()}))
    check(summary['seal'] == FROZEN, 'additional observations changed')
    verify_files(BULK, dict(result, **{'focused.json': packed(summary)}), create)
    return summary


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(verify(a.controlled, a.create))
