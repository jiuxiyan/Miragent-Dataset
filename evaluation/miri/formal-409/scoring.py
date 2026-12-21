"""Miragent Miri 409 正式评分。只读取评测端的测量记录并判定，不执行方法、候选、编译器或解释器。

判分规则：
* 每题一个结论。全部官方目标配置与题级语义检查都通过才记 pass。
* 语义检查由入口守卫、全部继承配置、全部保持项配置合取而成。
* 环境、超时、证据缺失、无法归因均为未决；只要有未决，该题即未决，题级通过率与组宏平均留空。
* 分母固定为 409 题、408 个输入组。无补丁与方法超时按失败单列。整份测量在身份不符时拒收。
"""
from collections import OrderedDict
import re

from common import (SCHEMA_HISTORY, SCHEMA_REQUEST, SCHEMA_STORE, ENTRY, check, digest, mark, parse, read, sha, index)

PASS = 'pass'
BEHAVIOR = ('behavior_changed', 'undefined_behavior')
REJECTED = BEHAVIOR + ('entry_violation', 'target_rejected', 'build_rejected')
UNRESOLVED = ('invalid_measurement', 'not_run', 'infra_error', 'evaluator_timeout')
OUTCOMES = (PASS,) + REJECTED + UNRESOLVED
SUBMISSION_STATES = ('delivered', 'no_patch', 'method_timeout')
# 测量记录里每份回执的公开字段：只有终止类别、测试状态、观察拒绝标识与绑定摘要。
# 不含预期值、观察值、输出日志与命令行。
RECEIPT_FIELDS = ('code', 'timed_out', 'memory_waited', 'outcome', 'summary', 'tests', 'rejects',
                  'candidate_sha256', 'composed_sha256', 'contract_version', 'sandbox', 'duration_ns',
                  'stdout_sha256', 'stderr_sha256')


def run_issue(r):
    """运行层的未决原因：内存看护未放行、超时。"""
    if r.get('memory_waited'):
        return 'infra_error'
    if r.get('timed_out') or r.get('outcome') == 'timeout':
        return 'evaluator_timeout'
    return None


def target_state(r):
    """官方目标配置：退出 0 且运行完整结束。编译失败、Miri 诊断、非零退出与未完整结束都不是通过。"""
    issue = run_issue(r)
    if issue:
        return issue
    if r['outcome'] == 'compile_error':
        return 'build_rejected'
    if r['outcome'] == 'ok' and r['code'] == 0:
        return PASS
    if r['outcome'].startswith(('miri:', 'exit:')):
        return 'target_rejected'
    return 'invalid_measurement'


def _test_run(r, tests):
    """测试类运行的公共判定。返回 (状态或 None, 是否通过)。登记数量的测试全部通过、无忽略、无过滤才算完整。"""
    issue = run_issue(r)
    if issue:
        return issue, False
    if r['outcome'] == 'compile_error':
        return 'build_rejected', False
    if r['outcome'] == 'test_fail':
        return 'behavior_changed', False
    if r['outcome'].startswith('miri:'):
        return 'undefined_behavior', False
    complete = (r['outcome'] == 'ok' and r['code'] == 0 and r['summary'] == [tests, 0, 0, 0, 0]
                and len(r['tests']) == tests and all(v == 'ok' for v in r['tests'].values()))
    if complete:
        return None, True
    return 'invalid_measurement', False


def inherited_state(r, tests):
    """继承检查：登记数量的旧测试全部通过，无忽略、无过滤。"""
    state, ok = _test_run(r, tests)
    return PASS if ok else state


def keep_state(r, tests):
    """保持项：登记数量的测试全部通过，且没有任何观察位置报告拒绝。"""
    state, ok = _test_run(r, tests)
    if not ok:
        return state
    return PASS if not r['rejects'] else 'behavior_changed'


def _reduce(states):
    """合取：全部通过才通过；否则未决优先，再取第一个失败状态。"""
    if all(s == PASS for s in states):
        return PASS
    return next((s for s in states if s in UNRESOLVED), next(s for s in states if s != PASS))


def semantic_state(held, measurement):
    """题级语义检查：入口守卫、全部继承配置与全部保持项配置的合取。未决优先。"""
    if measurement is None:
        return 'not_run'
    if measurement.get('state') != 'observed':
        return measurement.get('state') if measurement.get('state') in UNRESOLVED else 'invalid_measurement'
    check(set(measurement) == {'state', 'engine', 'guard', 'targets', 'semantic'}, 'measurement fields')
    sem = measurement['semantic']
    if sem is None:
        return 'not_run'
    check(set(sem) == {'inherited', 'keep'}, 'semantic fields')
    states = [PASS if measurement['guard'].get('ok') is True else 'entry_violation']
    for item in held['inherited']:
        r = sem['inherited'].get(item['profile'])
        states.append(inherited_state(r, item['tests']) if r else 'not_run')
    for name in held['keep']['profiles']:
        runs = sem['keep'].get(name) or []
        if runs:
            states.extend(keep_state(r, held['keep']['tests']) for r in runs)
        else:
            states.append('not_run')
    return _reduce(states)


def check_states(task, held, measurement):
    """题内每一项检查的状态：每个目标配置一项，另有恒存在的题级语义槽。"""
    states = OrderedDict()
    if measurement is not None and measurement['state'] in UNRESOLVED:
        # A task-level outage covers every slot. Do not manufacture missing targets.
        for req in task['requirements']:
            if req['kind'] == 'target':
                states[req['slot']] = measurement['state']
        states['heldout'] = measurement['state']
        return states
    for req in task['requirements']:
        if req['kind'] == 'target':
            r = (measurement or {}).get('targets', {}).get(req['slot'])
            states[req['slot']] = target_state(r) if r else 'not_run'
    if held is None:
        states['heldout'] = 'not_run'          # 没有正式语义记录的题不能通过
    else:
        states['heldout'] = semantic_state(held, measurement)
    return states


def task_result(task, held, submission, measurement):
    """单题结论。submission 为 None 表示没有提交：按 not_run 计入未决，不丢弃也不推测。"""
    if submission is None:
        return dict(status='unresolved', outcome='not_run', submission='missing', checks={})
    if submission['state'] != 'delivered':
        return dict(status='failed', outcome=submission['state'], submission=submission['state'], checks={})
    checks = check_states(task, held, measurement)
    status = _reduce(list(checks.values()))
    return dict(status=PASS if status == PASS else 'unresolved' if status in UNRESOLVED else 'failed',
                outcome=status, submission='delivered', checks=checks)


def bind(measurement, task, submission):
    """测量与候选、契约的绑定。任何一份回执属于别的候选或别的契约版本，整份测量拒收。"""
    check(measurement.get('state') in ('observed',) + UNRESOLVED, 'unknown measurement state')
    if measurement['state'] != 'observed':
        check(set(measurement) == {'state', 'report'} and measurement['state'] != 'not_run',
              'pending measurement fields')
        check(type(measurement.get('report')) is str and measurement['report'].strip(), 'unresolved measurement needs a report')
        return
    check(set(measurement) == {'state', 'engine', 'guard', 'targets', 'semantic'}, 'measurement fields')
    check(measurement['engine'] == 'miri', 'engine')
    check(type(measurement['guard']) is dict and type(measurement['guard'].get('ok')) is bool, 'entry guard record')
    targets = {req['slot'] for req in task['requirements'] if req['kind'] == 'target'}
    check(set(measurement['targets']) == targets, 'measurement must cover exactly the official configurations')
    runs = list(measurement['targets'].values())
    sem = measurement['semantic']
    if sem is not None:
        check(set(sem) == {'inherited', 'keep'}, 'semantic fields')
        check(all(type(v) is list and v for v in sem['keep'].values()), 'every measured keep profile needs at least one run')
        runs += list(sem['inherited'].values()) + [r for v in sem['keep'].values() for r in v]
    for r in runs:
        check_receipt(r, submission, task)


def check_receipt(r, submission, task):
    """单份回执的绑定与形状。任何一份回执属于别的候选或别的契约版本，整份测量拒收。"""
    check(type(r) is dict and set(r) == set(RECEIPT_FIELDS), 'receipt fields')
    check(r['candidate_sha256'] == submission['source_sha256'], 'receipt of another candidate')
    check(type(r['contract_version']) is dict and r['contract_version'].get('sha') == task['contract'], 'receipt of another contract')
    check(all(digest(r[k]) for k in ('composed_sha256', 'stdout_sha256', 'stderr_sha256')), 'receipt digests')
    check(type(r['code']) is int or r['code'] is None, 'exit code')
    check(r['outcome'] in ('ok', 'compile_error', 'test_fail', 'timeout') or re.fullmatch(r'(miri|exit):\w+', r['outcome']),
          'outcome')
    check(type(r['timed_out']) is bool and type(r['memory_waited']) is bool and type(r['sandbox']) is bool, 'flags')
    check(type(r['duration_ns']) is int and r['duration_ns'] >= 0, 'duration')
    check(r['summary'] is None or (type(r['summary']) is list and len(r['summary']) == 5), 'test summary')
    check(type(r['tests']) is dict and all(v in ('ok', 'FAILED', 'ignored') for v in r['tests'].values()), 'test states')
    check(type(r['rejects']) is list and all(type(x) is str for x in r['rejects']), 'rejects')


def aggregate(results, groups):
    """固定分母的汇总。有未决时通过率与组宏平均为空。"""
    ids = sorted(results)
    fixed = sum(r['status'] == PASS for r in results.values())
    unresolved = sum(r['status'] == 'unresolved' for r in results.values())
    buckets = {}
    for i in ids:
        buckets.setdefault(groups[i], []).append(results[i]['status'])
    macro = None if unresolved else sum(sum(s == PASS for s in v) / len(v) for v in buckets.values()) / len(buckets)
    return dict(denominator=len(ids), fixed=fixed, failed=len(ids) - fixed - unresolved, unresolved=unresolved,
                rate=None if unresolved else fixed / len(ids), group_count=len(buckets), group_macro_rate=macro)


class Round:
    """一次方法运行的历史信封。方法身份、候选摘要与试验编号在 intake 时固定。"""

    def __init__(self, envelope, suite, heldout):
        check(set(envelope) == {'schema', 'suite', 'run', 'submissions'} and envelope['schema'] == SCHEMA_HISTORY,
              'history envelope must have exactly schema, suite, run, submissions')
        check(envelope['suite'] == suite['suite'], 'expected the current suite')
        check(type(envelope['run']) is str and re.fullmatch(r'[A-Za-z0-9._-]{1,80}', envelope['run']), 'run id')
        check(type(envelope['submissions']) is list, 'submissions')
        self.suite, self.run = suite, envelope['run']
        self.tasks = index(suite['tasks'])
        self.held = index(heldout)
        self.groups = {i: t['group'] for i, t in self.tasks.items()}
        self.submissions = {}
        for s in envelope['submissions']:
            check(type(s) is dict and set(s) == {'id', 'state', 'source', 'selection'}, 'submission fields')
            check(s['id'] in self.tasks and s['id'] not in self.submissions, 'unknown or repeated submission')
            check(s['state'] in SUBMISSION_STATES and type(s['selection']) is dict, 'submission state')
            entry = dict(s)
            if s['state'] == 'delivered':
                src = s['source']
                check(type(src) is str and src.strip() and '\r' not in src and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', src),
                      'candidate source must be UTF-8 text without control characters')
                entry['source_sha256'] = sha(src.encode('utf-8'))
                entry['unchanged_input'] = entry['source_sha256'] == self.tasks[s['id']]['input']
            else:
                check(s['source'] is None, 'only delivered submissions carry a source')
                entry.update(source_sha256=None, unchanged_input=False)
            entry['trial'] = mark([self.suite['suite'], self.run, s['id'], s['state'], entry['source_sha256']])
            self.submissions[s['id']] = entry

    @property
    def request(self):
        """交给评测端的请求。只含身份、摘要和可见约束，不含任何测试内容或期望值。"""
        return dict(schema=SCHEMA_REQUEST, suite=self.suite['suite'], run=self.run, requests=[
            dict(id=i, trial=v['trial'], state=v['state'], source_sha256=v['source_sha256'],
                 contract=self.tasks[i]['contract'], binding=mark(self.tasks[i]['requirements']),
                 editable=self.tasks[i]['editable'],
                 entry=(self.held[i]['entry'] if i in self.held and v['state'] == 'delivered' else None))
            for i, v in sorted(self.submissions.items())])

    def audit(self):
        """交接核对的结果：只有数量、标识与摘要。"""
        counts = {s: sum(v['state'] == s for v in self.submissions.values()) for s in SUBMISSION_STATES}
        return dict(suite=self.suite['suite'], run=self.run, request=mark(self.request), submissions=len(self.submissions),
                    missing=len(self.tasks) - len(self.submissions), **counts,
                    unchanged_input=sorted(i for i, v in self.submissions.items() if v.get('unchanged_input')),
                    candidates={i: v['source_sha256'] for i, v in sorted(self.submissions.items()) if v['state'] == 'delivered'})

    def score(self, store=None, pin=None):
        """有评测端存储时逐项判定；没有时只给出未决范围。"""
        check((store is None) == (pin is None), 'supply evaluator store and trusted digest together')
        measured = {}
        if store is not None:
            raw = read(store / 'manifest.json')
            check(digest(pin) and sha(raw) == pin, 'evaluator manifest does not match the trusted digest')
            doc = parse(raw)
            check(set(doc) == {'schema', 'suite', 'run', 'request', 'observations'} and doc['schema'] == SCHEMA_STORE,
                  'evaluator manifest fields')
            check((doc['suite'], doc['run'], doc['request']) == (self.suite['suite'], self.run, mark(self.request)),
                  'evaluator manifest belongs to another suite, run or request')
            check(type(doc['observations']) is list, 'observations')
            seen = set()
            for row in doc['observations']:
                check(set(row) == {'id', 'trial', 'source', 'contract', 'binding', 'measurement'}, 'observation fields')
                i = row['id']
                check(i in self.submissions and self.submissions[i]['state'] == 'delivered' and i not in seen,
                      'unrequested or repeated measurement')
                seen.add(i)
                sub, task = self.submissions[i], self.tasks[i]
                check(row['trial'] == sub['trial'] and row['source'] == sub['source_sha256'] and row['contract'] == task['contract'],
                      'measurement of another candidate or contract')
                check(row['binding'] == mark(task['requirements']), 'measurement of another requirement set')
                try:
                    bind(row['measurement'], task, sub)
                except ValueError as exc:
                    raise ValueError('rejected measurement for %s: %s' % (i, exc)) from None
                measured[i] = row['measurement']
        # 已交付但没有测量记录的题按 not_run 计入未决，不丢弃，也不推测
        results = {i: task_result(t, self.held.get(i), self.submissions.get(i), measured.get(i)) for i, t in self.tasks.items()}
        scopes = sorted({t.get('scope') or 'unspecified' for t in self.tasks.values()})
        report = dict(schema='miragent-miri-409-score/1', suite=self.suite['suite'], run=self.run,
                      request=mark(self.request), store=pin, **aggregate(results, self.groups),
                      by_scope={s: aggregate({i: r for i, r in results.items() if (self.tasks[i].get('scope') or 'unspecified') == s},
                                             self.groups) for s in scopes},
                      results=[dict(id=i, group=self.tasks[i]['group'], scope=self.tasks[i].get('scope'), **results[i],
                                    trial=(self.submissions.get(i) or {}).get('trial')) for i in sorted(results)])
        return report
