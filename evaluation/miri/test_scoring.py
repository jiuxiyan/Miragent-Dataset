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
import scoring as s
from common import SCHEMA_HISTORY, SCHEMA_STORE, check, load, mark, packed, sha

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
    held = dict(id=i, evidence_class='dual' if scope == 'direct' else 'specified', plans=plans, contract=mark([i, 'contract']), entry=dict(calls=[], helpers=[], calls_any=[]))
    held['binding'] = mark(held)
    requirements = [dict(kind='target', slot=p['slot'], binding=mark(p)) for p in plans[:2]]
    requirements.append(dict(kind='semantic', slot='heldout', binding=held['binding']))
    task = dict(id=i, input=mark(i), input_tree=mark([i]), contract=held['contract'], requirements=requirements,
                group=group, scope=scope, editable=['src/main.rs'], support={}, admission=None)
    return task, held


def world(purpose='calibration'):
    tasks, held = zip(fixture('A', 'libtest', 'one', 'direct'), fixture('B', 'in-crate', 'two', 'structural'),
                      fixture('C', 'libtest', 'one', 'direct'))
    suite = dict(schema='miragent-miri-407-suite/1', measurement_suite=mark(['service', purpose]), tools=mark('test tools'), purpose=purpose, tasks=list(tasks))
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
    return dict(schema=SCHEMA_STORE, suite=trial.measurement_suite, run=trial.run, tools=trial.suite['tools'],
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
            self.assertEqual(report['by_evidence']['specified']['rate'], 1.0)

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

    def test_unchanged_input_is_flagged_in_audit(self):
        hist, suite, held = self.args
        suite['tasks'][0]['input'] = sha(hist['submissions'][0]['source'].encode())
        hist['suite'] = suite['suite'] = s.unseal(suite, 'suite')
        self.assertEqual(s.Round(hist, suite, held).audit()['unchanged_input'], ['A'])


class ReleasedTasks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import release
        cls.suite, cls.held = release.release()

    def history(self, submissions):
        return dict(schema=SCHEMA_HISTORY, suite=self.suite['suite'], run='test-407',
                    method=dict(version='test', policy='fixed'), submissions=submissions)

    def test_denominators(self):
        tasks = self.suite['tasks']
        self.assertEqual(len(tasks), 407)
        self.assertEqual(len({t['group'] for t in tasks}), 406)
        self.assertEqual(sum(len(t['requirements']) for t in tasks), 862)
        self.assertTrue(all(t['admission'] for t in tasks))
        self.assertNotEqual(self.suite['suite'], self.suite['measurement_suite'])

    def test_no_patch_and_method_timeout(self):
        rows = [submission(t['id'], 'method_timeout' if t['id'] == 'M-017' else 'no_patch')
                for t in self.suite['tasks']]
        out = s.Round(self.history(rows), self.suite, self.held).score()
        self.assertEqual((out['denominator'], out['group_count'], out['failed']), (407, 406, 407))
        self.assertEqual((out['no_patch'], out['method_timeout'], out['unresolved']), (406, 1, 0))
        self.assertEqual((out['rate'], out['group_macro_rate']), (0, 0))
        self.assertEqual({k: v['denominator'] for k, v in out['by_evidence'].items()},
                         {'dual': 82, 'specified': 325})

    def test_no_result_for_missing_case(self):
        rows = [submission(t['id'], 'no_patch') for t in self.suite['tasks'] if t['id'] != 'M-017']
        out = s.Round(self.history(rows), self.suite, self.held).score()
        self.assertEqual((out['unresolved'], out['failed']), (1, 406))
        self.assertIsNone(out['rate'])
        self.assertIsNone(out['group_macro_rate'])

    def test_shared_choice_and_independent_evaluation(self):
        rows = [submission(i) for i in ['M-252', 'M-336']]
        trial = s.Round(self.history(rows), self.suite, self.held)
        a, b = trial.request['requests']
        self.assertEqual(a['source_sha256'], b['source_sha256'])
        self.assertNotEqual(a['trial'], b['trial'])
        self.assertEqual(trial.request['suite'], self.suite['measurement_suite'])
        self.assertEqual(trial.score()['suite'], self.suite['suite'])
        for field, other in [('source', 'fn main() { }'), ('selection', dict(sequence=2))]:
            bad = copy.deepcopy(rows)
            bad[1][field] = other
            with self.assertRaises(ValueError):
                s.Round(self.history(bad), self.suite, self.held)
        cases = {i: dict(status='pass', outcome='pass') for i in trial.tasks}
        cases['M-252'] = dict(status='failed', outcome='entry_violation')
        report = s.aggregate(cases, trial.groups)
        self.assertEqual((report['rate'], report['group_macro_rate']), (406 / 407, 405.5 / 406))

    def test_unlisted_task_and_foreign_release(self):
        with self.assertRaises(ValueError):
            s.Round(self.history([submission('INVALID')]), self.suite, self.held)
        history = dict(self.history([]), suite=self.suite['measurement_suite'])
        with self.assertRaises(ValueError):
            s.Round(history, self.suite, self.held)

    def test_candidates_keep_nested_helpers(self):
        import dataset
        import release
        from common import read
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp).resolve()
            ids = ['M-296', 'M-305', 'M-306', 'M-322']
            files = release.method_files(set(ids))
            dataset.write_tree(tmp / 'inputs', files)
            trial = s.Round(self.history([submission(i) for i in ids]), self.suite, self.held)
            dataset.handoff(trial, trial.request, tmp / 'inputs', tmp / 'bundle')
            for i in ids:
                dest = tmp / 'bundle/candidates' / i
                self.assertEqual(len(trial.tasks[i]['support']), 5)
                self.assertEqual(read(dest / trial.tasks[i]['editable'][0]), b'fn main() {}')
                for name in trial.tasks[i]['support']:
                    self.assertEqual(read(dest / name), files[i + '/' + name])
            for name in ('M-296/utils/mod.rs', 'M-296/REQUIREMENTS.md'):
                (tmp / 'inputs' / name).write_bytes(b'changed\n')
                with self.assertRaises(ValueError):
                    dataset.handoff(trial, trial.request, tmp / 'inputs', tmp / 'bad')
                (tmp / 'inputs' / name).write_bytes(files[name])
            with self.assertRaises(ValueError):
                dataset.handoff(trial, dict(trial.request, requests=[]), tmp / 'inputs', tmp / 'bad')

    def test_inputs_have_matching_constraints(self):
        from common import INPUTS, records
        for row in records(INPUTS / 'inputs.jsonl'):
            body = (INPUTS / row['id'] / 'REQUIREMENTS.md').read_text()
            self.assertIn(row['editable'][0], body)
            self.assertIn('core operation', body)

    def test_relative_input_path(self):
        import argparse
        import dataset
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp).resolve()
            (tmp / 'a').mkdir()
            self.assertEqual(dataset.input_path(tmp / 'a/../inputs'), tmp / 'inputs')
            (tmp / 'alias').symlink_to(tmp / 'a', target_is_directory=True)
            with self.assertRaises(argparse.ArgumentTypeError):
                dataset.input_path(tmp / 'alias/inputs')

    def test_export_filter(self):
        import release
        self.assertEqual(len(release.method_files()), 837)
        self.assertEqual(len(release.method_files({'M-017'})), 5)
        with self.assertRaises(ValueError):
            release.method_files({'INVALID'})


if __name__ == '__main__':
    unittest.main(verbosity=2)
