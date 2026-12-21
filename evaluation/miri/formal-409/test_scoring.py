#!/usr/bin/env python3
"""Offline v2 regression. Synthetic fixtures do not count as runtime validation."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build
import scoring as s
from common import SCHEMA_HISTORY, SCHEMA_STORE, check, load, mark, packed, sha

VAULT = None
if '--vault' in sys.argv:
    at = sys.argv.index('--vault')
    VAULT = Path(sys.argv[at + 1])
    del sys.argv[at:at + 2]

NONCE = mark('synthetic instance')


def submission(i, state='delivered'):
    return dict(id=i, state=state, source='fn main() {}' if state == 'delivered' else None,
                selection=dict(sequence=1))


def plan(kind, name, runner):
    ids = [] if kind == 'target' else [mark([kind, n]) for n in range(4)]
    points = [[mark([kind, 1, n]), t] for n, t in enumerate(ids)] if kind not in ('target', 'inherited') else []
    if kind in ('entry', 'behavior'):
        runner = 'instrumented'
    return dict(kind=kind, slot=name, flags=['x', 'y'], target='aarch64-apple-darwin', revision=name,
                runner='ui' if kind == 'target' else runner, tests=ids, points=points, sandbox=True,
                repeat=3 if kind in ('keep', 'behavior') else 1, client=mark(kind), argv=mark([kind, name]))


def fixture(i, runner, group, scope):
    plans = [plan('target', i + '.' + x, runner) for x in ['left', 'right']]
    plans += [plan(k, p, runner) for k in ('inherited', 'keep', 'entry', 'behavior') for p in ['a', 'b']]
    held = dict(id=i, plans=plans, contract=mark([i, 'contract']), entry=dict(calls=[], helpers=[], calls_any=[]))
    held['binding'] = mark(held)
    requirements = [dict(kind='target', slot=p['slot'], binding=mark(p)) for p in plans[:2]]
    requirements.append(dict(kind='semantic', slot='heldout', binding=held['binding']))
    task = dict(id=i, input=mark(i), input_tree=mark([i]), contract=held['contract'], requirements=requirements,
                group=group, scope=scope, editable=['src/main.rs'], support={}, admission=None)
    return task, held


def world(purpose='calibration'):
    tasks, held = zip(fixture('A', 'libtest', 'one', 'direct'), fixture('B', 'in-crate', 'two', 'structural'),
                      fixture('C', 'libtest', 'one', 'direct'))
    suite = dict(schema='miragent-miri-409-suite/2', tools=mark('test tools'), purpose=purpose, tasks=list(tasks))
    suite['suite'] = mark(suite)
    history = dict(schema=SCHEMA_HISTORY, suite=suite['suite'], run='synthetic',
                   method=dict(version='v1', policy='first'), submissions=[submission(i) for i in 'ABC'])
    return history, suite, list(held)


def measurement(trial, i, nonce=NONCE):
    task, held = trial.tasks[i], trial.held[i]
    sub = trial.submissions[i]
    source, key = sub['source_sha256'], sub['trial']
    m = dict(state='observed', engine='miri', targets={}, guard=dict(ok=True), semantic={}, prepared={})
    for p in held['plans']:
        kind, slot = p['kind'], p['slot']
        body = source if kind in ('target', 'entry') else mark([source, p['client']])
        tree = mark({task['editable'][0]: body, **task['support']})
        spec = mark(p)
        m['prepared'][spec] = s.build_key(key, p, body, p['argv'], tree)
        runs = []
        for ordinal in range(p['repeat']):
            exe = s.execution_key(nonce, key, spec, ordinal)
            tests = p['tests']
            runs.append(dict(code=0, timed_out=False, memory_waited=False, outcome='ok', ordinal=ordinal, trial=key,
                             instance=mark([exe, 'instance']), execution=exe, raw_sha256=mark([exe, 'raw']),
                             tests=dict.fromkeys(tests, 'ok'), order=tests.copy(), diagnostic=False,
                             summary=[len(tests), 0, 0, 0, 0] if tests else None,
                             events=[[oid, True] for oid, _ in p['points']], rejects=[], attributed=[],
                             contract_version=task['contract'], candidate_sha256=source, composed_sha256=body,
                             sandbox=True, duration_ns=1, stdout_sha256=mark('same'), stderr_sha256=mark('same'),
                             client=p['client'], spec=spec, tree_sha256=tree, argv_sha256=p['argv']))
        if kind == 'target':
            m['targets'][slot] = runs[0]
        else:
            m['semantic'].setdefault(kind, {})[slot] = runs
    return m


def manifest(trial):
    obs = [dict(id=i, trial=sub['trial'], source=sub['source_sha256'], contract=trial.tasks[i]['contract'],
                binding=mark(trial.tasks[i]['requirements']), measurement=measurement(trial, i))
           for i, sub in trial.submissions.items() if sub['state'] == 'delivered']
    return dict(schema=SCHEMA_STORE, suite=trial.suite['suite'], run=trial.run, tools=trial.suite['tools'],
                nonce=NONCE, request=mark(trial.request), observations=obs)


def fail(r, n=0):
    owner = r['order'][n]
    r['tests'][owner] = 'FAILED'
    r.update(code=101, outcome='test_fail', summary=[len(r['order'])-1, 1, 0, 0, 0], attributed=[owner])
    if r['events']:
        r['events'][n][1] = False
        r['rejects'] = [r['events'][n][0]]


class Synthetic(unittest.TestCase):
    def setUp(self):
        self.args = world()
        self.trial = s.Round(*self.args)
        self.doc = manifest(self.trial)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()

    def score(self, doc=None, trial=None, pin=None):
        payload = packed(self.doc if doc is None else doc)
        (self.folder / 'manifest.json').write_bytes(payload)
        return (trial or self.trial).score(self.folder, sha(payload) if pin is None else pin)

    def changed(self, change, i=0):
        doc = copy.deepcopy(self.doc)
        change(doc['observations'][i]['measurement'])
        return self.score(doc)['results'][i]['outcome']

    def test_changed_observation_even_with_recomputed_build_key(self):
        # A preparer cannot substitute a different main or a different execution profile.
        for kind, field in [('entry', 'composed_sha256'), ('entry', 'argv_sha256'), ('behavior', 'argv_sha256')]:
            doc = copy.deepcopy(self.doc)
            m = doc['observations'][0]['measurement']
            record = m['semantic'][kind]['a'][0]
            plan = next(p for p in self.trial.held['A']['plans'] if mark(p) == record['spec'])
            record[field] = mark('substitution')
            record['tree_sha256'] = mark({'src/main.rs': record['composed_sha256']})
            m['prepared'][record['spec']] = s.build_key(record['trial'], plan, record['composed_sha256'],
                                                       record['argv_sha256'], record['tree_sha256'])
            with self.assertRaises(ValueError):
                self.score(doc)

    def test_two_observations_are_independent(self):
        for kind, outcome in [('entry', 'entry_violation'), ('behavior', 'behavior_changed')]:
            self.assertEqual(self.changed(lambda m: fail(m['semantic'][kind]['b'][0])), outcome)
            def incomplete(m):
                fail(m['semantic'][kind]['a'][0])
                m['semantic'][kind]['a'][0]['attributed'] = []
            self.assertEqual(self.changed(incomplete), 'invalid_measurement')

    def test_good_and_group_macro(self):
        report = self.score()
        self.assertEqual((report['fixed'], report['rate'], report['group_macro_rate']), (3, 1, 1))
        self.doc['observations'][0]['measurement']['guard']['ok'] = False
        report = self.score()
        self.assertEqual((report['fixed'], report['rate'], report['group_macro_rate']), (2, 2/3, .75))

    def test_pending_preserves_reason_for_the_entire_task(self):
        for reason in s.PENDING:
            self.doc['observations'][0]['measurement'] = dict(state=reason, report='measurement unavailable')
            report = self.score()
            row = report['results'][0]
            self.assertEqual((row['status'], row['outcome']), ('unresolved', reason))
            self.assertEqual(set(row['checks'].values()), {reason})
            self.assertEqual((report['fixed'], report['failed'], report['unresolved']), (2, 0, 1))
            self.assertIsNone(report['rate'])
            self.assertIsNone(report['group_macro_rate'])
            self.assertEqual(report['by_scope']['structural']['rate'], 1.0)

    def test_pending_needs_nonempty_report_and_no_partial_targets(self):
        base = dict(state='infra_error')
        for bad in [base, dict(base, report='  '), dict(base, report=False), dict(base, report='ok', targets={})]:
            self.doc['observations'][0]['measurement'] = bad
            with self.assertRaises(ValueError):
                self.score()

    def test_missing_and_non_delivery(self):
        hist, suite, held = self.args
        hist['submissions'] = [submission('A', 'no_patch'), submission('B', 'method_timeout')]
        trial = s.Round(hist, suite, held)
        rep = trial.score()
        self.assertEqual([rep[k] for k in ['fixed', 'failed', 'unresolved', 'no_patch', 'method_timeout']], [0, 2, 1, 1, 1])
        self.assertEqual(rep['results'][2]['submission'], 'missing')
        self.assertEqual(self.trial.score()['unresolved'], 3)
        self.doc['observations'].pop(0)
        self.assertEqual(self.score()['results'][0]['outcome'], 'not_run')

    def test_independent_calibration_cannot_grant_admission(self):
        trial = s.Round(*world('formal'))
        self.assertEqual(self.score(manifest(trial), trial)['outcomes'], {'not_admitted': 3})
        with self.assertRaises(ValueError):
            self.score(trial=trial)

    def test_wrong_pin_or_foreign_run(self):
        with self.assertRaisesRegex(ValueError, 'trusted digest'):
            self.score(pin=mark('wrong'))
        for key in ['schema', 'suite', 'request', 'run', 'nonce', 'tools']:
            with self.assertRaises(ValueError, msg=key):
                self.score(dict(self.doc, **{key: mark('wrong')}))
        for key in ['id', 'trial', 'source', 'contract', 'binding']:
            doc = copy.deepcopy(self.doc)
            doc['observations'][1][key] = mark('wrong')
            with self.assertRaises(ValueError, msg=key):
                self.score(doc)
        with self.assertRaises(ValueError):
            self.score(dict(self.doc, observations=self.doc['observations'] * 2))

    def test_foreign_receipt_or_build_rejected(self):
        for field in ('candidate_sha256', 'composed_sha256', 'tree_sha256', 'argv_sha256', 'contract_version',
                      'spec', 'execution', 'trial', 'client'):
            with self.assertRaises(ValueError, msg=field):
                self.changed(lambda m: m['semantic']['inherited']['a'][0].update({field: mark('wrong')}))
        def swap(m):
            left, right = m['targets'].values()
            m['targets'].update({'A.left': right, 'A.right': left})
        for mutate in [swap, lambda m: m['targets'].update({'A.right': m['targets']['A.left']}),
                       lambda m: m['targets'].pop('A.left'), lambda m: m['semantic']['keep']['a'].reverse(),
                       lambda m: m['semantic']['keep']['a'].__setitem__(2, m['semantic']['keep']['a'][0]),
                       lambda m: m['semantic']['keep'].update(extra=[]),
                       lambda m: m['targets']['A.right'].update(instance=m['targets']['A.left']['instance']),
                       lambda m: m['targets']['A.right'].update(extra='bad')]:
            with self.assertRaises(ValueError):
                self.changed(mutate)

    def test_complete_and_incomplete_failures_both_runners(self):
        for i in (0, 1):
            for kind in ('keep', 'inherited', 'entry', 'behavior'):
                def run(change):
                    return self.changed(lambda m: change(m['semantic'][kind]['a'][0]), i)
                want = 'entry_violation' if kind == 'entry' else 'behavior_changed'
                self.assertEqual(run(fail), want)
                for mutate in [lambda r: r['tests'].pop(r['order'][2]),
                               lambda r: r['tests'].update({r['order'][2]: 'ignored'}),
                               lambda r: r.update(summary=[2, 1, 0, 0, 1]),
                               lambda r: r.update(summary=[4, 0, 0, 0, 0]),
                               lambda r: r.update(summary=None), lambda r: r.update(attributed=[]),
                               lambda r: r.update(sandbox=False), lambda r: r.update(code=0)]:
                    self.assertEqual(run(lambda r: (fail(r), mutate(r))), 'invalid_measurement')
                for mutate in [lambda r: r.update(tests=dict.fromkeys('wxyz', 'ok')),
                               lambda r: r['order'].append(r['order'][0]),
                               lambda r: r['tests'].update(foreign='ok')]:
                    with self.assertRaises(ValueError):
                        run(mutate)
                self.assertEqual(self.changed(lambda m: m['semantic'][kind].pop('b'), i), 'not_run')
                if kind in ('keep', 'behavior'):
                    self.assertEqual(self.changed(lambda m: m['semantic'][kind]['a'].__delitem__(slice(1, None)), i),
                                     'invalid_measurement')
                    self.assertEqual(run(lambda r: r['events'].pop()), 'invalid_measurement')
                    self.assertEqual(run(lambda r: r.update(rejects=[r['events'][0][0]])), 'invalid_measurement')

    def test_terminal_states_and_precedence(self):
        for code, out, diagnostic, want in [(1, 'compile_error', True, 'build_rejected'), (1, 'miri:ub', True, 'target_rejected'),
                                            (101, 'exit:101', False, 'target_rejected'), (0, 'exit:9', False, 'invalid_measurement'),
                                            (1, 'miri:ub', False, 'invalid_measurement')]:
            self.assertEqual(self.changed(lambda m: m['targets']['A.left'].update(code=code, outcome=out, diagnostic=diagnostic)), want)
        self.assertEqual(self.changed(lambda m: m['semantic']['keep']['a'][0].update(code=1, outcome='miri:ub', diagnostic=True)),
                         'undefined_behavior')
        for flags, want in [({'timed_out': True}, 'evaluator_timeout'), ({'memory_waited': True}, 'infra_error')]:
            def edit(m):
                m['guard']['ok'] = False
                m['targets']['A.right'].update(flags)
            self.assertEqual(self.changed(edit), want)

    def test_envelope_and_selection(self):
        hist, suite, held = self.args
        for key, value in [('run', '../bad'), ('suite', mark('other')), ('schema', 'old'), ('method', {})]:
            with self.assertRaises(ValueError):
                s.Round(dict(hist, **{key: value}), suite, held)
        for key, value in [('id', 'Z'), ('state', 'other'), ('source', '\x00'), ('selection', {}), ('extra', None),
                           ('state', 'no_patch')]:
            with self.assertRaises(ValueError):
                s.Round(dict(hist, submissions=[dict(submission('A'), **{key: value})]), suite, held)
        with self.assertRaises(ValueError):
            s.Round(dict(hist, submissions=[submission('A')] * 2), suite, held)
        for mutate in [lambda e: e['method'].update(version='v2'), lambda e: e['method'].update(policy='different'),
                       lambda e: e['submissions'][0]['selection'].update(sequence=2),
                       lambda e: e['submissions'][0].update(source='fn main(){ }')]:
            changed = copy.deepcopy(hist)
            mutate(changed)
            trial = s.Round(changed, suite, held)
            self.assertNotEqual(self.trial.request, trial.request)
            with self.assertRaises(ValueError):
                self.score(trial=trial)
        row = self.trial.request['requests'][0]
        for key in ('source', 'selection', 'method', 'tests', 'expected'):
            self.assertNotIn(key, row)

    def test_changed_semantic_binding(self):
        hist, suite, held = self.args
        for key, value in [('revision', 'foreign'), ('flags', ['y', 'x']), ('runner', 'in-crate'),
                           ('target', 'i686-unknown-linux-gnu'), ('repeat', 2)]:
            data = copy.deepcopy(held)
            data[0]['plans'][0][key] = value
            with self.assertRaises(ValueError):
                s.Round(hist, suite, data)
            data[0]['binding'] = s.unseal(data[0], 'binding')
            with self.assertRaises(ValueError):
                s.Round(hist, suite, data)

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
        hist, suite, held = self.args
        suite['tasks'][0]['input'] = sha(hist['submissions'][0]['source'].encode())
        hist['suite'] = suite['suite'] = s.unseal(suite, 'suite')
        self.assertEqual(s.Round(hist, suite, held).audit()['unchanged_input'], ['A'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
