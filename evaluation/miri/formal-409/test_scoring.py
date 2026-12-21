#!/usr/bin/env python3
"""Miragent Miri 409 正式评分器的回归测试。只用 Python 3.9+ 标准库；不执行任何 Rust 代码。

合成用例不依赖任何私有数据，任何人都可以运行：
    python3 -I -B evaluation/miri/formal-409/test_scoring.py
受控回读演练需要评测端的回归存储（由受控工具 regress 用已验收题的演练候选实测生成）：
    python3 -I -B evaluation/miri/formal-409/test_scoring.py --vault "$MIRI_VAULT"
"""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
import scoring
from common import SCHEMA_HISTORY, SCHEMA_STORE, check, mark, packed, records, sha

VAULT = None
if '--vault' in sys.argv:
    at = sys.argv.index('--vault')
    VAULT = sys.argv[at + 1]
    del sys.argv[at:at + 2]


def dig(text):
    return hashlib.sha256(text.encode()).hexdigest()


def receipt(task, source, outcome='ok', code=0, tests=None, rejects=()):
    """一份合成的测量回执：字段集合与评测端产出的公开字段完全相同。"""
    tests = dict(tests or {})
    summary = [sum(v == 'ok' for v in tests.values()), sum(v == 'FAILED' for v in tests.values()),
               sum(v == 'ignored' for v in tests.values()), 0, 0] if tests else None
    return dict(code=code, timed_out=outcome == 'timeout', memory_waited=False, outcome=outcome, summary=summary,
                tests=tests, rejects=list(rejects), candidate_sha256=dig(source),
                composed_sha256=dig('composed' + source + outcome + str(sorted(tests))),
                contract_version=dict(sha=task['contract']), sandbox=True, duration_ns=1000,
                stdout_sha256=dig('out'), stderr_sha256=dig('err'))


def make_task(ident, targets, inherited, keep_profiles, keep_tests=2, group=None, scope='direct', calibrated=True):
    """合成一道题：套件行与（已校准时）语义记录。"""
    reqs = [dict(binding=dig('target-' + ident + s), kind='target', slot=s) for s in targets]
    held = None
    if calibrated:
        held = dict(id=ident, scope=scope, dual_end=scope == 'direct', entry=dict(calls=[], calls_any=[], helpers=[]),
                    inherited=[dict(profile=p, flags=[], tests=n) for p, n in inherited],
                    keep=dict(profiles=list(keep_profiles), tests=keep_tests,
                              observations=[dict(id='obs1', behavior_class='返回值')]),
                    calibrated=True)
        held['binding'] = mark(held)
        reqs.append(dict(binding=held['binding'], kind='semantic', slot='heldout'))
    task = dict(id=ident, group=group or ident, contract=dig('contract-' + ident), input=dig('input-' + ident),
                old=dig('old-' + ident), reference=dig('ref-' + ident), scope=scope if calibrated else None,
                state='accepted' if calibrated else 'specified', editable=['src/main.rs'], requirements=reqs)
    return task, held


def make_suite(tasks):
    suite = dict(schema='miragent-miri-409-suite/1', tasks=tasks)
    suite['suite'] = mark(suite)
    return suite


def envelope(suite, subs, run='run-1'):
    return dict(schema=SCHEMA_HISTORY, suite=suite['suite'], run=run, submissions=subs)


def delivered(ident, source='fn main() {}'):
    return dict(id=ident, state='delivered', source=source, selection=dict())


def measurement(task, held, source, targets=None, inherited=None, keep=None, guard=True):
    """合成一份全部通过的测量；个别槽位可替换为别的回执。"""
    targets = targets or {req['slot']: receipt(task, source) for req in task['requirements'] if req['kind'] == 'target'}
    sem = None
    if held is not None:
        inherited = inherited or {p['profile']: receipt(task, source, tests={'%s::t%d' % (p['profile'], i): 'ok'
                                                                           for i in range(p['tests'])})
                                  for p in held['inherited']}
        keep = keep or {name: [receipt(task, source, tests={'keep::t%d' % i: 'ok' for i in range(held['keep']['tests'])})
                               for _ in range(3)] for name in held['keep']['profiles']}
        sem = dict(inherited=inherited, keep=keep)
    return dict(state='observed', engine='miri', guard=dict(ok=guard), targets=targets, semantic=sem)


def store(trial, measurements, directory):
    """按评测端的格式落一份测量存储，返回 (目录, pin)。measurements 为 None 的题不出观测行。"""
    rows = []
    for ident, sub in sorted(trial.submissions.items()):
        if sub['state'] == 'delivered' and measurements.get(ident) is not None:
            task = trial.tasks[ident]
            rows.append(dict(id=ident, trial=sub['trial'], source=sub['source_sha256'], contract=task['contract'],
                             binding=mark(task['requirements']), measurement=measurements[ident]))
    raw = packed(dict(schema=SCHEMA_STORE, suite=trial.suite['suite'], run=trial.run, request=mark(trial.request),
                      observations=rows))
    folder = Path(directory).resolve()          # 系统临时目录可能经符号链接，先解析成真实路径
    (folder / 'manifest.json').write_bytes(raw)
    return folder, sha(raw)


def world():
    """四道合成题：A 与 C 同输入组，B 是 structural，D 尚未校准。"""
    a, ha = make_task('M-A', ['A.stack', 'A.tree'], [('sb', 4), ('tb', 4)], ['sb', 'tb'], keep_tests=3, group='G1')
    b, hb = make_task('M-B', ['B.default'], [('default-strict', 3)], ['default-strict'], keep_tests=1, group='G2',
                      scope='structural')
    c, hc = make_task('M-C', ['C.default'], [('sb', 2)], ['sb'], group='G1')
    d, hd = make_task('M-D', ['D.default'], [('sb', 2)], ['sb'], group='G3', calibrated=False)
    suite = make_suite([a, b, c, d])
    return suite, {'M-A': ha, 'M-B': hb, 'M-C': hc, 'M-D': hd}


class Synthetic(unittest.TestCase):
    """评分规则的合成回归。"""

    def setUp(self):
        self.suite, self.held = world()
        self.measured = measurement(self.suite['tasks'][0], self.held['M-A'], 'fn main() {}')

    def score(self, subs, measurements, run='run-1', mutate=None):
        trial = scoring.Round(envelope(self.suite, subs, run), self.suite, held_of(self.held))
        with tempfile.TemporaryDirectory() as tmp:
            folder, pin = store(trial, measurements, tmp)
            if mutate:
                mutate(folder)
                pin = sha((folder / 'manifest.json').read_bytes())
            return trial, trial.score(folder, pin)

    def results(self, report):
        return {r['id']: r for r in report['results']}

    def test_all_checks_pass(self):
        meas = {i: measurement(t, self.held[i], 'fn main() {}') for i, t in tasks_of(self.suite).items()}
        _, report = self.score([delivered(i) for i in meas], meas)
        rows = self.results(report)
        self.assertEqual([rows[i]['status'] for i in ('M-A', 'M-B', 'M-C')], ['pass'] * 3)
        self.assertEqual(rows['M-D']['status'], 'unresolved')
        self.assertEqual(rows['M-A']['checks'], {'A.stack': 'pass', 'A.tree': 'pass', 'heldout': 'pass'})
        self.assertEqual((report['denominator'], report['fixed'], report['unresolved']), (4, 3, 1))
        self.assertIsNone(report['rate'])

    def test_target_rejections(self):
        for outcome, code, want in (('compile_error', 1, 'build_rejected'), ('miri:ub', 1, 'target_rejected'),
                                    ('exit:101', 101, 'target_rejected'), ('miri:unsupported', 1, 'target_rejected')):
            m = measurement(self.suite['tasks'][0], self.held['M-A'], 'fn main() {}',
                            targets={'A.stack': receipt(self.suite['tasks'][0], 'fn main() {}', outcome, code),
                                     'A.tree': receipt(self.suite['tasks'][0], 'fn main() {}')})
            _, report = self.score([delivered('M-A')], {'M-A': m})
            row = self.results(report)['M-A']
            self.assertEqual((row['status'], row['outcome'], row['checks']['A.stack']), ('failed', want, want))

    def test_semantic_rejections(self):
        task, held = self.suite['tasks'][0], self.held['M-A']
        base = lambda **kw: measurement(task, held, 'fn main() {}', **kw)
        cases = dict(
            guard=base(guard=False),
            inherited=dict(base(inherited={'sb': receipt(task, 'fn main() {}', 'test_fail', 101, {'sb::t0': 'FAILED'}),
                                           'tb': receipt(task, 'fn main() {}', tests={'tb::t%d' % i: 'ok' for i in range(4)})})),
            keep=base(keep={'sb': [receipt(task, 'fn main() {}', 'test_fail', 101, {'keep::t1': 'FAILED'})],
                            'tb': [receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(3)})]}),
            ub=base(keep={'sb': [receipt(task, 'fn main() {}', 'miri:ub', 1, {'keep::t%d' % i: 'ok' for i in range(3)})],
                          'tb': [receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(3)})]}))
        for name, m in cases.items():
            _, report = self.score([delivered('M-A')], {'M-A': m})
            row = self.results(report)['M-A']
            want = dict(guard='entry_violation', inherited='behavior_changed', keep='behavior_changed', ub='undefined_behavior')[name]
            self.assertEqual((row['status'], row['outcome'], row['checks']['heldout']), ('failed', want, want), name)

    def test_compile_failure_is_not_a_behavior_change(self):
        task, held = self.suite['tasks'][0], self.held['M-A']
        m = measurement(task, held, 'fn main() {}',
                        inherited={'sb': receipt(task, 'fn main() {}', 'compile_error', 1),
                                   'tb': receipt(task, 'fn main() {}', tests={'tb::t%d' % i: 'ok' for i in range(4)})})
        _, report = self.score([delivered('M-A')], {'M-A': m})
        row = self.results(report)['M-A']
        self.assertEqual((row['status'], row['outcome']), ('failed', 'build_rejected'))

    def test_unfinished_or_incomplete_runs_are_invalid(self):
        task, held = self.suite['tasks'][0], self.held['M-A']
        partial = receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(2)})     # 少跑一个测试
        ignored = receipt(task, 'fn main() {}', tests={'keep::t0': 'ok', 'keep::t1': 'ignored', 'keep::t2': 'ok'})
        for bad in (partial, ignored):
            m = measurement(task, held, 'fn main() {}',
                            keep={'sb': [bad], 'tb': [receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(3)})]})
            _, report = self.score([delivered('M-A')], {'M-A': m})
            self.assertEqual(self.results(report)['M-A']['outcome'], 'invalid_measurement')

    def test_rejected_observation_is_a_behavior_change(self):
        task, held = self.suite['tasks'][0], self.held['M-A']
        m = measurement(task, held, 'fn main() {}',
                        keep={'sb': [receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(3)},
                                         rejects=['obs1'])],
                              'tb': [receipt(task, 'fn main() {}', tests={'keep::t%d' % i: 'ok' for i in range(3)})]})
        _, report = self.score([delivered('M-A')], {'M-A': m})
        self.assertEqual(self.results(report)['M-A']['outcome'], 'behavior_changed')

    def test_unresolved_dominates(self):
        task = self.suite['tasks'][0]
        m = measurement(task, self.held['M-A'], 'fn main() {}',
                        targets={'A.stack': receipt(task, 'fn main() {}', 'timeout', None),
                                 'A.tree': receipt(task, 'fn main() {}', 'miri:ub', 1)})
        _, report = self.score([delivered('M-A')], {'M-A': m})
        row = self.results(report)['M-A']
        self.assertEqual((row['status'], row['outcome']), ('unresolved', 'evaluator_timeout'))
        self.assertIsNone(report['rate'])
        self.assertIsNone(report['group_macro_rate'])

    def test_memory_wait_is_infra_error(self):
        task = self.suite['tasks'][0]
        r = receipt(task, 'fn main() {}')
        r.update(memory_waited=True, code=None, outcome='exit:0')
        m = measurement(task, self.held['M-A'], 'fn main() {}', targets={'A.stack': r, 'A.tree': receipt(task, 'fn main() {}')})
        _, report = self.score([delivered('M-A')], {'M-A': m})
        self.assertEqual(self.results(report)['M-A']['outcome'], 'infra_error')

    def test_pending_preserves_reason_for_the_entire_task(self):
        for reason in ('invalid_measurement', 'infra_error', 'evaluator_timeout'):
            record = dict(state=reason, report='measurement unavailable')
            _, report = self.score([delivered('M-A')], {'M-A': record})
            row = self.results(report)['M-A']
            self.assertEqual((row['status'], row['outcome']), ('unresolved', reason))
            self.assertEqual(set(row['checks'].values()), {reason})
            self.assertIsNone(report['rate'])
            self.assertIsNone(report['group_macro_rate'])

    def test_pending_needs_nonempty_report_and_no_partial_targets(self):
        base = dict(state='infra_error')
        for bad in [base, dict(base, report='  '), dict(base, report=False), dict(base, report='ok', targets={})]:
            with self.assertRaises(ValueError):
                self.score([delivered('M-A')], {'M-A': bad})

    def test_missing_measurement_is_not_run(self):
        _, report = self.score([delivered('M-A')], {'M-A': None})
        self.assertEqual(self.results(report)['M-A']['outcome'], 'not_run')

    def test_no_patch_and_method_timeout_are_failures(self):
        subs = [dict(id='M-A', state='no_patch', source=None, selection={}),
                dict(id='M-B', state='method_timeout', source=None, selection={})]
        _, report = self.score(subs, {})
        rows = self.results(report)
        self.assertEqual((rows['M-A']['status'], rows['M-A']['submission']), ('failed', 'no_patch'))
        self.assertEqual((rows['M-B']['status'], rows['M-B']['submission']), ('failed', 'method_timeout'))
        self.assertEqual((report['fixed'], report['failed'], report['unresolved']), (0, 2, 2))

    def test_fixed_denominator_and_group_macro(self):
        subs = [delivered('M-A'), delivered('M-C'), dict(id='M-B', state='no_patch', source=None, selection={})]
        meas = {i: measurement(t, self.held[i], 'fn main() {}') for i, t in (('M-A', self.suite['tasks'][0]),
                                                                           ('M-C', self.suite['tasks'][2]))}
        _, report = self.score(subs, meas)
        self.assertEqual((report['denominator'], report['fixed'], report['failed'], report['unresolved']), (4, 2, 1, 1))
        self.assertIsNone(report['rate'])
        self.assertEqual(report['by_scope']['direct']['fixed'], 2)
        self.assertEqual(report['by_scope']['structural']['fixed'], 0)
        self.assertEqual(report['by_scope']['unspecified']['unresolved'], 1)

    def test_rates_when_nothing_is_unresolved(self):
        self.suite = make_suite(self.suite['tasks'][:3])
        self.held.pop('M-D')
        subs = [delivered('M-A'), delivered('M-B'), delivered('M-C')]
        meas = {i: measurement(t, self.held[i], 'fn main() {}') for i, t in tasks_of(self.suite).items()}
        _, report = self.score(subs, meas)
        self.assertEqual((report['denominator'], report['group_count']), (3, 2))
        self.assertEqual(report['rate'], 1.0)
        self.assertEqual(report['group_macro_rate'], 1.0)
        bad = measurement(self.suite['tasks'][2], self.held['M-C'], 'fn main() {}', guard=False)
        _, report = self.score(subs, dict(meas, **{'M-C': bad}))
        self.assertEqual(report['rate'], 2 / 3)
        self.assertEqual(report['group_macro_rate'], (0.5 + 1.0) / 2)

    def test_uncalibrated_task_cannot_pass(self):
        task_d = self.suite['tasks'][3]
        m = dict(state='observed', engine='miri', guard=dict(ok=True),
                 targets={'D.default': receipt(task_d, 'fn main() {}')}, semantic=None)
        _, report = self.score([delivered('M-D')], {'M-D': m})
        row = self.results(report)['M-D']
        self.assertEqual((row['status'], row['outcome'], row['checks']['heldout']), ('unresolved', 'not_run', 'not_run'))

    def test_binding_rejects_foreign_receipts(self):
        task = self.suite['tasks'][0]

        def other_candidate(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'][0]['measurement']['targets']['A.stack']['candidate_sha256'] = dig('someone else')
            (folder / 'manifest.json').write_bytes(packed(doc))

        def other_contract(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'][0]['measurement']['semantic']['keep']['sb'][2]['contract_version']['sha'] = dig('old')
            (folder / 'manifest.json').write_bytes(packed(doc))

        def other_requirements(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'][0]['binding'] = dig('other requirement set')
            (folder / 'manifest.json').write_bytes(packed(doc))

        def other_trial(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'][0]['trial'] = dig('other trial')
            (folder / 'manifest.json').write_bytes(packed(doc))

        def dropped_slot(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            del doc['observations'][0]['measurement']['targets']['A.tree']
            (folder / 'manifest.json').write_bytes(packed(doc))

        def unrequested(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'].append(dict(doc['observations'][0], id='M-B'))
            (folder / 'manifest.json').write_bytes(packed(doc))

        def extra_field(folder):
            doc = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
            doc['observations'][0]['measurement']['targets']['A.stack']['expected_log'] = []
            (folder / 'manifest.json').write_bytes(packed(doc))

        for name, mutate in (('candidate', other_candidate), ('contract', other_contract),
                             ('requirements', other_requirements), ('trial', other_trial), ('slot', dropped_slot),
                             ('unrequested', unrequested), ('extra field', extra_field)):
            with self.assertRaises(ValueError, msg=name):
                self.score([delivered('M-A')], {'M-A': measurement(task, self.held['M-A'], 'fn main() {}')}, mutate=mutate)

    def test_pin_must_match_the_store(self):
        trial = scoring.Round(envelope(self.suite, [delivered('M-A')]), self.suite, held_of(self.held))
        with tempfile.TemporaryDirectory() as tmp:
            folder, pin = store(trial, {'M-A': measurement(self.suite['tasks'][0], self.held['M-A'], 'fn main() {}')}, tmp)
            with self.assertRaisesRegex(ValueError, 'trusted digest'):
                trial.score(folder, dig('a digest of something else'))
            (folder / 'manifest.json').write_bytes((folder / 'manifest.json').read_bytes() + b' ')
            with self.assertRaisesRegex(ValueError, 'trusted digest'):
                trial.score(folder, pin)

    def test_store_must_belong_to_this_run_and_request(self):
        m = {'M-A': measurement(self.suite['tasks'][0], self.held['M-A'], 'fn main() {}')}
        trial = scoring.Round(envelope(self.suite, [delivered('M-A')]), self.suite, held_of(self.held))
        with tempfile.TemporaryDirectory() as tmp:
            folder, pin = store(trial, m, tmp)
            other_run = scoring.Round(envelope(self.suite, [delivered('M-A')], run='run-2'), self.suite, held_of(self.held))
            with self.assertRaisesRegex(ValueError, 'another suite, run or request'):
                other_run.score(folder, pin)
            other_source = scoring.Round(envelope(self.suite, [delivered('M-A', 'fn main() { std::process::exit(0); }')]),
                                         self.suite, held_of(self.held))
            with self.assertRaisesRegex(ValueError, 'another suite, run or request'):
                other_source.score(folder, pin)

    def test_without_store_everything_is_unresolved(self):
        trial = scoring.Round(envelope(self.suite, [delivered('M-A'), delivered('M-B')]), self.suite, held_of(self.held))
        report = trial.score()
        self.assertEqual((report['fixed'], report['failed'], report['unresolved'], report['rate'], report['store']),
                         (0, 0, 4, None, None))
        self.assertEqual(self.results(report)['M-A']['outcome'], 'not_run')

    def test_envelope_is_validated(self):
        base = envelope(self.suite, [delivered('M-A')])
        held = held_of(self.held)
        bad = dict(
            schema=dict(base, schema='other/1'),
            extra=dict(base, note=''),
            suite=dict(base, suite=dig('another suite')),
            run=dict(base, run='../escape'),
            unknown=envelope(self.suite, [delivered('M-Z')]),
            repeated=envelope(self.suite, [delivered('M-A'), delivered('M-A')]),
            state=envelope(self.suite, [dict(id='M-A', state='crashed', source=None, selection={})]),
            source=envelope(self.suite, [dict(id='M-A', state='no_patch', source='fn main() {}', selection={})]),
            control=envelope(self.suite, [delivered('M-A', 'fn main() {}\x00')]),
            fields=envelope(self.suite, [dict(id='M-A', state='delivered', source='fn main() {}', selection={}, extra=1)]))
        for name, doc in bad.items():
            with self.assertRaises(ValueError, msg=name):
                scoring.Round(doc, self.suite, held)
        self.assertEqual(scoring.Round(envelope(self.suite, []), self.suite, held).audit()['missing'], 4)

    def test_request_carries_only_visible_constraints(self):
        subs = [delivered('M-A'), delivered('M-D'), dict(id='M-B', state='no_patch', source=None, selection={})]
        trial = scoring.Round(envelope(self.suite, subs), self.suite, held_of(self.held))
        request = trial.request
        self.assertEqual(set(request), {'schema', 'suite', 'run', 'requests'})
        for row in request['requests']:
            self.assertEqual(set(row), {'id', 'trial', 'state', 'source_sha256', 'contract', 'binding', 'editable', 'entry'})
            self.assertNotIn('source', row)
        by_id = {r['id']: r for r in request['requests']}
        self.assertEqual(by_id['M-A']['entry'], self.held['M-A']['entry'])
        self.assertIsNone(by_id['M-D']['entry'])
        self.assertIsNone(by_id['M-B']['entry'])
        audit = trial.audit()
        self.assertEqual((audit['delivered'], audit['no_patch'], audit['missing']), (2, 1, 1))
        self.assertEqual(audit['unchanged_input'], [])

    def test_interface_location_cannot_mention_private_checks(self):
        """接口的位置说明会原样交给方法端：提到隐藏测试或评测器的措辞必须让发布失败。"""
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'reference.rs').write_text('fn main() {}', encoding='utf-8')
            contract = dict(preserved_interface=[dict(path='main', signature='fn main()', location='crate 根')],
                            editable=['src/main.rs'], entry_calls=[], entry_calls_any=[], entry_helpers=[],
                            reference=dict(file='reference.rs', lineage='new'), inherited=dict(profiles=[], test_count=0),
                            keep=dict(profiles=[], observations=[]))
            self.assertEqual(build.projection(contract, folder)['preserved_interface'][0]['location'], 'crate 根')
            for bad in ('受保护符号，继承检查 aligned_layout 按名称使用它', '评测器不要求候选保留', 'used by the keep tests',
                        'checked by the entry guard'):
                contract['preserved_interface'][0]['location'] = bad
                with self.assertRaises(ValueError, msg=bad):
                    build.projection(contract, folder)

    def test_requirements_render_index_form(self):
        """`index:<变量名>` 渲染成方法可读的下标表达式写法。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['index:v']], helpers=[]))
        self.assertIn('下标表达式 `v[i]`', build.requirements_text(task))
        self.assertIn('取子切片 `v[a..b]`、赋值 `v[i] = v` 与字段访问不算', build.requirements_text(task))
        self.assertIn('至少其一', build.requirements_text(task))

    def test_requirements_render_type_form(self):
        """`type:<类型记号>` 渲染成方法可读的类型写法；`fn` 记号说明是函数指针类型。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['type:fn']], helpers=[]))
        self.assertIn('函数指针类型 `fn(..)`', build.requirements_text(task))
        self.assertNotIn('调用 `fn`', build.requirements_text(task))
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['type:MaybeUninit']], helpers=[]))
        self.assertIn('类型 `MaybeUninit`', build.requirements_text(task))

    def test_requirements_render_pattern_form(self):
        """`pattern:<变体路径>` 渲染成模式写法，不说成"调用"。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=['pattern:E::V1'], calls_any=[], helpers=[]))
        self.assertIn('模式 `E::V1(..)`', build.requirements_text(task))
        self.assertNotIn('调用 `E::V1`', build.requirements_text(task))

    def test_requirements_render_index_store_form(self):
        """`index-store:` 渲染成经下标写入的写法。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['index-store:']], helpers=[]))
        self.assertIn('经下标写入 `buf[i] = v`', build.requirements_text(task))

    def test_requirements_render_place_form(self):
        """`place:` 渲染成按名字取值或取地址的写法。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['place:X']], helpers=[]))
        self.assertIn('以名字 `X` 取值或取地址', build.requirements_text(task))

    def test_requirements_render_deref_ref_forms(self):
        """`deref-ref:` / `deref-ref-mut:` 渲染成由解引用建立引用的写法。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['deref-ref:', 'deref-ref-mut:']], helpers=[]))
        self.assertIn('由解引用建立共享引用 `&*p`', build.requirements_text(task))
        self.assertIn('由解引用建立可变引用 `&mut *p`', build.requirements_text(task))

    def test_requirements_mention_repeated_calls_only_for_static_state(self):
        """原题带 static 状态的题，方法可见约束注明评测在同一进程内多次调用 main；其余题不提这一句。"""
        task = dict(id='M-X', preserved_interface=[], entry=dict(calls=[], calls_any=[['deref-store:']], helpers=[]))
        self.assertIn('经指针写入', build.requirements_text(task))
        self.assertIn('`main` 必须正常返回', build.requirements_text(task))      # 原题末尾的哨兵 panic! 不是需要保留的功能
        self.assertNotIn('多次调用', build.requirements_text(task))
        self.assertIn('同一进程内多次调用 `main`', build.requirements_text(task, static_state=True))
        source = ('static SYNC: AtomicUsize = AtomicUsize::new(0);\n'
                  '// static NOT_AN_ITEM: u8 = 0;\n'
                  'pub static N: usize = 1;\nstatic mut COUNTER: u32 = 0;\n'
                  'fn main() { let s: &\'static str = "static FAKE: u8 = 0;"; let _r = &SYNC; }\n')
        names = [''.join(m.group(0).split()).rstrip(':') for m in build.STATIC_ITEM.finditer(build.masked(source))]
        self.assertEqual(names, ['staticSYNC', 'pubstaticN', 'staticmutCOUNTER'])     # 注释与字符串里的不算
        self.assertEqual(build.STATIC_ITEM.findall(build.masked('fn main() { let x = 1; }\n')), [])
        # 原题有意不释放分配的题（Box::leak、mem::forget 等）注明隐藏检查报泄漏；其余题不提
        self.assertNotIn('未释放的堆分配', build.requirements_text(task))
        self.assertIn('不得留下未释放的堆分配', build.requirements_text(task, leak_prone=True))
        leaking = 'let x: &u8 = Box::leak(Box::new(1)); std::mem::forget(x); let y = b.into_raw();\n'
        self.assertEqual(len(build.LEAKING.findall(build.masked(leaking))), 3)
        self.assertEqual(build.LEAKING.findall(build.masked('fn main() { let v = vec![1]; v.push(2); }\n')), [])

    def test_unchanged_input_is_flagged_in_audit(self):
        """把去注释的原题原样交回：摘要等于方法输入摘要，交接核对必须点名。"""
        rows = copy.deepcopy(self.suite['tasks'])
        rows[0]['input'] = dig('fn main() {}')
        suite = make_suite(rows)
        trial = scoring.Round(envelope(suite, [delivered('M-A'), delivered('M-C')]), suite, held_of(self.held))
        self.assertEqual(trial.audit()['unchanged_input'], ['M-A'])


def tasks_of(suite):
    return {t['id']: t for t in suite['tasks']}


def held_of(held):
    """语义记录列表；尚未校准的题没有记录。"""
    return [h for h in held.values() if h is not None]


class ControlledReadback(unittest.TestCase):
    """受控回读演练：评测端对已验收题的演练候选做过真实测量，公开评分器须按预期判分。"""

    @classmethod
    def setUpClass(cls):
        if VAULT is None:
            raise unittest.SkipTest('controlled readback needs --vault')
        cls.root = Path(VAULT) / 'formal-409/stores/regression'
        check((cls.root / 'anchors.json').is_file(), 'regression store missing: run the controlled tool regress first')
        cls.anchors = json.loads((cls.root / 'anchors.json').read_text(encoding='utf-8'))
        cls.release, cls.heldout = build.mini_suite(cls.anchors['anchors'])
        cls.accepted = {a['id']: a for a in json.loads((HERE / 'acceptance.json').read_text(encoding='utf-8'))['tasks']}

    def score(self, tag):
        folder = self.root / tag
        trial = scoring.Round(json.loads((folder / 'envelope.json').read_text(encoding='utf-8')), self.release, self.heldout)
        raw = (folder / 'manifest.json').read_bytes()
        return trial, trial.score(folder, sha(raw))

    def test_real_measurements_score_as_expected(self):
        for tag, info in sorted(self.anchors['roles'].items()):
            role = info['role']
            submitted = {s['id'] for s in json.loads((self.root / tag / 'envelope.json').read_text(encoding='utf-8'))['submissions']}
            _, report = self.score(tag)
            # 没有该演练角色的锚点题不在信封里：按 not_run 计入未决，分母不变
            self.assertEqual(report['denominator'], len(self.anchors['anchors']), tag)
            self.assertEqual(report['unresolved'], len(self.anchors['anchors']) - len(submitted), tag)
            want = 'pass' if role in ('reference', 'equiv') else 'failed'
            self.assertEqual(report['fixed'], len(submitted) if want == 'pass' else 0, tag)
            for row in (r for r in report['results'] if r['id'] in submitted):
                self.assertEqual(row['status'], want, (tag, row['id']))
                if role == 'original':
                    self.assertEqual(row['outcome'], 'target_rejected', tag)
                elif role == 'wrong':
                    self.assertEqual(row['outcome'], 'behavior_changed', tag)
                elif role == 'omit':
                    kind = self.accepted[row['id']]['drill_kinds']['omit'][info['index']]['kind']
                    if kind == 'entry-bypasses-interface':
                        self.assertEqual(row['outcome'], 'entry_violation', tag)
                        self.assertEqual({k: v for k, v in row['checks'].items() if k != 'heldout'},
                                         {k: 'pass' for k in row['checks'] if k != 'heldout'}, tag)
                    else:
                        # 其余遗漏实现须被登记的拒绝路径拒绝；structural 题允许只由入口守卫拒绝
                        self.assertIn(row['outcome'], scoring.REJECTED, tag)

    def test_tampered_real_store_is_rejected(self):
        tag = 'reference'
        trial, _ = self.score(tag)
        raw = (self.root / tag / 'manifest.json').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            doc = json.loads(raw)
            measured = doc['observations'][0]['measurement']
            measured['targets'][next(iter(measured['targets']))]['candidate_sha256'] = dig('another candidate')
            (folder / 'manifest.json').write_bytes(packed(doc))
            with self.assertRaisesRegex(ValueError, 'trusted digest'):
                trial.score(folder, sha(raw))
            with self.assertRaisesRegex(ValueError, 'rejected measurement'):
                trial.score(folder, sha((folder / 'manifest.json').read_bytes()))


HERE = Path(__file__).resolve().parent

if __name__ == '__main__':
    unittest.main(verbosity=2)
