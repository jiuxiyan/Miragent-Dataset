"""Join each goal, configuration and comparison once. Keep initial limitations in the final view."""
from collections import Counter

from ..common import DELIVERY, check, ids, index, mark, records, table
from .baseline import BASELINE
from .boundaries import BOUNDARIES as EXTRA
from .controls import BULK
from .criteria import criteria
from .design import PLAN
from .review import BOUNDARIES as INITIAL, DISPOSITIONS


def coverage(tasks, held):
    conditions = criteria()
    primary = ids(BULK / 'contrasts.jsonl', 'check')
    focus = ids(BULK / 'focus.jsonl')
    goals, bindings = [], {}
    check(set(tasks) == set(conditions) == set(held), 'missing task preconditions')
    for plan in records(PLAN / 'goals.jsonl'):
        i, n, key = plan['a_id'], plan['ordinal'], plan['check']
        item = tasks[i]
        rule = held[i]
        initial = INITIAL.get((i, n))
        additional = i in EXTRA and n in EXTRA[i][0]
        scope = ('专项补充' if additional else '相邻行为') if initial else '常规观察'
        before, allowed = conditions[i]
        proof = primary[key]
        parts = index(rule['supplements'], 'layer')
        check(proof['a_id'] == i and proof['goal'] == plan['goal'] and
              parts['primary']['client'] == proof['client'] and parts['primary']['checks'][n-1] == key
              and all(proof[side]['receipt'] == parts['primary'][side] and proof[side]['ordinal'] == n
                      for side in ('old', 'reference')), 'wrong primary proof ' + i)
        extra = ''
        if additional:
            ix = parts['focus']['checks'].index(key)
            extra = focus[i]['isolation']['sites'][ix]
        check(additional == (key in parts.get('focus', {}).get('checks', [])), 'misplaced supplement')
        for b in plan['bindings']:
            check(b in item['bindings'] and b not in bindings, 'unbound or repeated target')
            bindings[b] = plan
        state = DISPOSITIONS[i][2] if i in DISPOSITIONS else ''
        goals.append(dict(编号=i, 包名=item['package'], 原版=item['version'], 实测参考=item['reference'],
                          目标=plan['goal'], 题内序号=n, 配置数=len(plan['bindings']), 适用条件=before,
                          观察量=plan['behavior'], 可识别差异=plan['contrast'], 允许变化或限制=allowed,
                          对应方式='单目标' if item['goals'] == 1 else '共享客户端，独立观察',
                          复核范围=scope, 主检查边界=initial or '', 专项说明=EXTRA[i][1] if additional else '',
                          初筛说明=state, 正常双端='通过', 错误替身='两端检出', 复建='一致',
                          fr7子项数=item['fr7_subchecks'], 原绑定=item['fr7_heldout'],
                          新绑定=rule['binding'], 检查标识=key, 主断言=proof['assertion'],
                          专项断言=extra, 独立纠正=parts['ownership']['checks'][0] if 'ownership' in parts else '',
                          主检查回执对照=mark(proof)))
    check(Counter(g['复核范围'] for g in goals) == {'常规观察': 163, '专项补充': 8, '相邻行为': 1}
          and len(index(goals, '主断言')) == len(index(goals, '检查标识')) == len(primary) == 172
          and len(bindings) == 456 and len(set(g['专项断言'] for g in goals if g['专项断言'])) == 8,
          'coverage populations')
    return goals, bindings


def review_rows(cases, goals):
    old = ids(BASELINE / 'sources.jsonl')
    units = index(table(DELIVERY / 'units.csv'))
    rows = []
    for x in cases:
        i = x['a_id']
        tests = [r for r in goals if r['编号'] == i]
        check(len(tests) == x['goals'] and sum(r['配置数'] for r in tests) == x['configurations']
              and units[i]['result_tree'] == x['verified_tree'], 'task scope ' + i)
        note = '未查到整文件重用，不推断历史不可见'
        if any(p['old_git_blob'] for p in old[i]['parts']):
            note = '旧文件重用，另有维护客户端' if i == 'L-026' else '旧文件重用'
        elif i == 'L-038':
            note = '原库子集'
        elif old[i]['shared_functions']:
            note = '同源题共享旧函数'
        rows.append(dict(编号=i, 包名=x['package'], 原版=x['version'], 实测参考=x['reference'],
                         批次=old[i]['batch'], 计分组=x['group'], 同源单元=x['source_group'],
                         严格单元=x['crate_group'], 目标=x['goals'], 配置=x['configurations'],
                         fr7子项数=x['fr7_subchecks'], 新增保持=1 + int(i in EXTRA),
                         新增纠正=int(i == 'A-089'), 保持合计=x['preserve'], 纠正合计=x['correct'],
                         必过子项=x['subchecks'], 既有来源=note, 主检查='双端通过并复建',
                         专项补充=EXTRA[i][1] if i in EXTRA else '',
                         初筛与边界=DISPOSITIONS[i][2] if i in DISPOSITIONS else '',
                         原合同=x['fr7_contract'], 新合同=x['contract'], 原绑定=x['fr7_heldout'],
                         新绑定=x['heldout'], 实测树=x['verified_tree']))
    return rows
