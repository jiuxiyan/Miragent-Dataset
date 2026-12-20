"""P5.141. Pre-register goal-specific normal observations without test data or expected values."""
from .baseline import BASELINE, goals, private
from ..common import (RW, DELIVERY, csvbytes, check, ids, jsonlines, mark, packed,
                      read, records, verify_files)
from collections import Counter

PLAN = RW / 'P5.141'
PLAN_PIN = 'd1ddfb840164eb432f9b47c158878fb610b9bbfe387408f123e086b17248a8fd'


def declarations(root):
    result = {}
    for row in read(private(root) / 'plans/scope.txt').decode().splitlines():
        i, parts = row.split(' ', 1)
        check(i not in result, 'duplicate plan ' + i)
        result[i] = [tuple(x.split('/')) for x in parts.split('|')]
    return result


def design(root=None, create=False):
    declared = declarations(root) if root else None
    if declared is None:
        declared = {}
        for row in records(PLAN / 'goals.jsonl'):
            declared.setdefault(row['a_id'], []).append((row['behavior'], row['contrast']))
    groups = goals()
    tasks = ids(DELIVERY / 'tasks.jsonl')
    src = ids(BASELINE / 'sources.jsonl')
    check(sorted(declared) == sorted(groups), 'plan member set')
    rows, view = [], []
    for i, by_goal in groups.items():
        t = tasks[i]
        check(len(declared[i]) == len(by_goal), 'normal goal count ' + i)
        for n, (slot, reqs) in enumerate(by_goal.items(), 1):
            behavior, contrast = declared[i][n-1]
            check(len(behavior) >= 7 and len(contrast) >= 3, 'empty semantic goal ' + i)
            ref = dict(a_id=i, goal=slot, ordinal=n, batch=src[i]['batch'], behavior=behavior,
                       contrast=contrast, original=t['original_tree'], reference=t['verified_tree'],
                       contract=t['contract'], selector=reqs[0]['selector'],
                       bindings=[x['binding'] for x in reqs])
            ref['check'] = mark(['normal-observation-v1', ref])
            rows.append(ref)
            view.append(dict(批次=ref['batch'], 编号=i, 包名=t['package'], 目标=slot, 题内序号=n,
                             目标配置数=len(reqs), 普通行为观察量=behavior, 应能识别的差异=contrast,
                             检查标识=ref['check']))
    summary = dict(tasks=len(groups), goals=len(rows), configurations=sum(len(r['bindings']) for r in rows),
                   assertions=len({x['check'] for x in rows}), by_wave=dict(Counter(r['batch'] for r in rows)),
                   plan=mark(rows), trials=0)
    check(len({(r['a_id'], r['goal']) for r in rows}) == len({r['behavior'] for r in rows}) ==
          summary['assertions'] == 172 and summary['configurations'] == 456, 'plan coverage')
    check(summary['plan'] == PLAN_PIN, 'plan identity')
    verify_files(PLAN, {'goals.jsonl': jsonlines(rows), 'goals.zh.csv': csvbytes(view),
                        'summary.json': packed(summary)}, create)
    return rows


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--controlled')
    ap.add_argument('--create', action='store_true')
    a = ap.parse_args()
    print(mark(design(a.controlled, a.create)))
