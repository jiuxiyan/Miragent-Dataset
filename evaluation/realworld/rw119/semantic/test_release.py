"""Public, offline fr-8 regressions. Only synthetic histories and invented parser tokens are used."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rw119.common import DELIVERY, ids, index, mark, packed, read, sha, table
from rw119.semantic import acceptance, scoring
from rw119.semantic.release import RELEASE, FR7, PIN, fr, registry, sc
from rw119.semantic.scoring import Round, native_route, native_status
from rw119.test_fr7 import fixture


def envelope(rows):
    return dict(schema=fr.SCHEMA, suite=PIN, run=mark('fr-8/offline-synthetic-only'), submissions=rows)


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, cls.held = registry()
        cls.tasks = index(cls.doc['tasks'])
        cls.parent = index(sc.suite())
        cls.single = envelope([fixture(cls.parent['A-089'])])
        cls.one = Round(cls.single)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / 'objects').mkdir()
        self.report = self.stream(b'synthetic evaluator issue')
        self.issue = dict(state='infra_error', report=self.report)
        self.missing = self.make('A-089', self.one, self.issue)

    def stream(self, raw):
        h = sha(raw)
        (self.root / 'objects' / h).write_bytes(raw)
        return h

    @staticmethod
    def make(i, rnd, meta, slot='heldout'):
        t = rnd.tasks[i]
        v = rnd.bound[i]
        return dict(a_id=i, source=v['source'], task=t['id'], trial=v['id'], slot=slot,
                    binding=index(t['requirements'], 'slot')[slot]['binding'], measurement=meta)

    def write(self, rows, rnd=None, **kw):
        rnd = rnd or self.one
        payload = dict(schema=fr.SCHEMA, suite=PIN, run=rnd.run,
                       request=mark(rnd.request), observations=rows)
        payload.update(kw)
        data = packed(payload)
        (self.root / 'manifest.json').write_bytes(data)
        return sha(data)

    def test_immutable_parent_and_denominator(self):
        self.assertEqual(sc.ACTIVE, 'fr-7')
        self.assertEqual(read(DELIVERY/'units.csv'), read(RELEASE/'units.csv'))
        self.assertEqual(packed(self.doc), read(RELEASE/'suite.json'))
        self.assertNotEqual(FR7, PIN)
        self.assertEqual(PIN, mark(sorted(t['id'] for t in self.tasks.values())))
        prior = ids(DELIVERY / 'heldout.jsonl')
        catalog = ids(RELEASE / 'tasks.jsonl')
        self.assertEqual(len(self.tasks), 119)
        self.assertEqual(sum(r['subchecks'] for r in catalog.values()), 251)
        self.assertEqual({i for i, x in catalog.items() if x['correct']}, {'A-089', 'L-014', 'L-015'})
        self.assertEqual(len({r['group'] for r in catalog.values()}), 111)
        a, l = [{t['group'] for i, t in catalog.items() if i.startswith(prefix)} for prefix in ('A-', 'L-')]
        self.assertEqual((len(a), len(l), a & l), (84, 28, {'A-108'}))
        for i, task in self.tasks.items():
            fr.sealed(task)
            parent = self.parent[i]
            self.assertNotEqual(parent['id'], task['id'])
            for key in ('a_id', 'input', 'old', 'group'):
                self.assertEqual(task[key], parent[key])
            self.assertEqual(task['reference'], catalog[i]['verified_tree'])
            self.assertEqual([r for r in task['requirements'] if r['kind'] == 'target'],
                             [r for r in parent['requirements'] if r['kind'] == 'target'])
            self.assertEqual(self.held[i]['inherited'], prior[i])
            self.assertNotEqual(self.held[i]['binding'], prior[i]['binding'])
            self.assertTrue(self.held[i]['supplements'])

    def test_goals_and_bindings(self):
        rows = table(RELEASE / 'requirements.csv')
        goals = index(table(RELEASE / 'coverage.zh.csv'), '检查标识')
        self.assertEqual(set(index(rows, 'binding')), set(index(table(DELIVERY/'requirements.csv'), 'binding')))
        self.assertEqual(len(rows), 456)
        self.assertEqual(len(goals), 172)
        self.assertEqual({q['observation'] for q in rows}, set(goals))
        self.assertTrue(all(q['contract'] == self.tasks[q['a_id']]['id']
                            and q['goal'] == goals[q['observation']]['目标'] for q in rows))
        self.assertEqual(acceptance.decision_matrix(), 952)

    def test_all_routes(self):
        # The historical fixture appends one space inside an editable line. It never runs anything.
        records = envelope([fixture(t) for t in self.parent.values()])
        rnd = Round(dict(records, run=mark('fr-7/offline-tests')))
        report = rnd.audit(rnd.request)
        self.assertEqual((report['verified'], report['executions']), (119, 0))
        self.assertEqual(sum(v['required'] for v in report['bindings']), 575)
        self.assertEqual(sum(v['subchecks'] for v in report['bindings']), 251)
        self.assertEqual({v['trial'] for v in report['bindings']}, {v['id'] for v in rnd.bound.values()})
        self.assertTrue(all(rnd.bound[i]['id'] != rnd.states[i]['id'] for i in rnd.bound))
        result = rnd.score()
        self.assertEqual(len(result['unresolved']), 119)
        # Byte-level baselines from the 58efa1a public CLI on these synthetic histories.
        self.assertEqual(sha(packed(rnd.request)),
                         'dbc463718d1a6bf60791aa865120b5c0fd58c03d79427db05ce80d31aab2b633')
        self.assertEqual(sha(packed(report)),
                         '73c9729f9c35066847dbc0aaac4aac87976a5c69d7e7b2c47d4387d8e460b512')
        self.assertEqual(sha(packed(result)),
                         '289ea054f13abdc31e6fd3a5a59aaa7e7c6e951b0113f138f29aba852f1a931b')

    def test_suite_and_request_not_interchangeable(self):
        with self.assertRaises(ValueError):
            Round(dict(self.single, suite=FR7))
        with self.assertRaises(ValueError):
            sc.submit(sc.suite(), self.single)
        request = deepcopy(self.one.request)
        request['requests'][0]['requirements'].pop()
        for doc in [request, dict(self.one.request, suite=FR7), dict(self.one.request, run=mark('wrong'))]:
            with self.assertRaises(ValueError):
                self.one.audit(doc)
        [(route, _)] = list(self.one.changed_cases(self.one.request))
        # The inherited mode is named exact_stdout. Restrict the check to real field names.
        for field in ('expected', 'stdout', 'stderr', 'original_code', 'fixed_code', 'histories'):
            self.assertNotIn(('"' + field + '":').encode(), packed(route))
        self.assertEqual(route['request'], mark(self.one.request))
        self.assertEqual(len(index(route['checks'], 'slot')['heldout']['supplements']), 3)

    def test_no_patch_and_incomplete_scores(self):
        rnd = Round(envelope([dict(a_id=i, state='no_patch', method_receipt=mark(['synthetic', i]))
                              for i in self.tasks]))
        r = rnd.score()
        self.assertEqual((r['denominator'], r['failed'], r['group_count'], r['rate']), (119, 119, 111, 0))
        self.assertEqual((r['by_source']['A']['denominator'], r['by_source']['L']['denominator']), (90, 29))
        incomplete = self.one.score(self.root, self.write([self.missing]))
        self.assertIsNone(incomplete['rate'])
        self.assertIsNone(incomplete['group_macro_rate'])
        self.assertEqual(incomplete['results'][0]['unresolved'], ['heldout'])
        self.assertEqual(incomplete['results'][0]['trial'], self.one.bound['A-089']['id'])
        self.assertEqual(incomplete['suite'], PIN)

    def test_archive_trust(self):
        good = self.write([self.missing])
        with self.assertRaises(ValueError):
            self.one.score(self.root)
        with self.assertRaises(ValueError):
            self.one.score(None, good)
        with self.assertRaises(ValueError):
            self.one.score(self.root, mark('wrong'))
        for k in ('schema', 'suite', 'request', 'run'):
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.one.score(self.root, self.write([self.missing], **{k: FR7}))
        for k in ('a_id', 'task', 'source', 'trial', 'slot', 'binding', 'unknown'):
            with self.subTest(k=k), self.assertRaises(ValueError):
                self.one.score(self.root, self.write([dict(self.missing, **{k: mark(k)})]))
        with self.assertRaises(ValueError):
            self.one.score(self.root, self.write([self.missing, self.missing]))
        with self.assertRaises(ValueError):
            self.one.score(self.root, self.write([dict(self.missing, binding=self.held['A-089']['inherited']['binding'])]))
        (self.root/'objects'/self.report).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.one.score(self.root, self.write([self.missing]))

    def native(self):
        out = b'ok\t1\ttoken1\nok\t2\ttoken2\n'
        source = mark('synthetic source')
        p = dict(self.held['A-001']['supplements'][0], expected=sha(out))
        meta = dict(native_route(p), engine='semantic', compiled_tree=source, after_tree=source,
                    checks_intact=True, postcondition=True, stdout=self.stream(out), stderr=sc.EMPTY,
                    state='observed', stage='run', code=0)
        return p, meta, source

    def test_native_positive_and_rejections(self):
        p, m, source = self.native()
        self.assertEqual(native_status(p, m, source, self.root), 'pass')
        for x in (b'', b'garbage\n', b'ok\t1\tsingle\n', b'ok\t1\tx\nok\t1\ty\n'):
            self.assertEqual(native_status(p, dict(m, stdout=self.stream(x)), source, self.root),
                             'invalid_measurement')
        for k in ('client', 'profile', 'check_binding', 'environment', 'lock', 'manifest', 'registry',
                  'build', 'engine', 'after_tree', 'compiled_tree'):
            with self.subTest(k=k), self.assertRaises(ValueError):
                native_status(p, dict(m, **{k: mark('unbound')}), source, self.root)
        for kw in [dict(code=True), dict(arguments=['1']), dict(code=101), dict(postcondition=1),
                   dict(stage='build'), dict(checks_intact=False), dict(extra='ignore')]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                native_status(p, dict(m, **kw), source, self.root)
        (self.root/'objects'/m['stdout']).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            native_status(p, m, source, self.root)

    def test_native_status_classes(self):
        p, m, source = self.native()
        for kind, change in [
                ('behavior_changed', dict(stdout=self.stream(b'ok\t1\tdifferent\nok\t2\ttoken2\n'))),
                ('wrong_result', dict(postcondition=False)),
                ('program_abort', dict(code=101, postcondition=False)),
                ('invalid_measurement', dict(code=71, postcondition=False)),
                ('behavior_changed', dict(code=71, postcondition=False, stdout=sc.EMPTY,
                                          stderr=self.stream(b'mismatch\t1\tbad\n'))),
                ('invalid_measurement', dict(code=71, postcondition=False, stdout=sc.EMPTY,
                                             stderr=self.stream(b'mismatch\t2\tbad\n'))),
                ('invalid_measurement', dict(stage='build', code=1, postcondition=False,
                                             stderr=self.stream(b'error: failed to download\n'))),
                ('build_rejected', dict(stage='build', code=1, postcondition=False,
                                        stderr=self.stream(b'error[E0000]: not accepted\n')))]:
            self.assertEqual(native_status(p, dict(m, **change), source, self.root), kind)

    def test_missing_or_reordered_subchecks(self):
        for i, h in self.held.items():
            pending = [dict(self.issue, check_binding=mark(p)) for p in h['supplements']]
            doc = dict(state='all_of', inherited=self.issue, supplements=pending)
            row = dict(a_id=i, slot='heldout', binding=h['binding'], measurement=doc,
                       source=self.tasks[i]['reference'])
            self.assertEqual(scoring.status(self.parent[i], h, row, self.root), 'invalid_measurement')
            for changed in [pending[:-1], pending + pending[:1], [dict(pending[0], check_binding=FR7)] + pending[1:],
                            *([pending[::-1]] if len(pending) > 1 else [])]:
                with self.subTest(case=i), self.assertRaises(ValueError):
                    scoring.status(self.parent[i], h, dict(row, measurement=dict(doc, supplements=changed)), self.root)
            with self.assertRaises(ValueError):
                scoring.status(self.parent[i], h, dict(row, measurement=dict(state='all_of', parts=[])), self.root)
            if i.startswith('L-'):
                with self.assertRaises(ValueError):
                    scoring.status(self.parent[i], h, dict(row, measurement=dict(doc, inherited=dict(
                        state='all_of', parts=[]))), self.root)

    def test_one_failure_cannot_be_offset(self):
        # Test only propagation after verdicts. The controls exercise the real raw parsers separately.
        required = self.one.tasks['A-089']['requirements']
        rows = [self.make('A-089', self.one, self.issue, q['slot']) for q in required]
        for target, sem, outcome in [('pass', 'pass', 'pass'), ('program_abort', 'pass', 'failed_target'),
                                     ('pass', 'wrong_result', 'failed_semantic'),
                                     ('pass', 'invalid_measurement', 'unresolved')]:
            with patch.object(scoring, 'status', side_effect=lambda t, h, r, root:
                              sem if r['slot'] == 'heldout' else target):
                result = self.one.score(self.root, self.write(rows))
                self.assertEqual(result['results'][0]['outcome'], outcome)
                self.assertIsNone(result['rate'])


if __name__ == '__main__':
    unittest.main()
