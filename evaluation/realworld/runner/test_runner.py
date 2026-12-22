"""Offline integration tests. Never run Rust or assume a candidate result."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import fr_core as fr, fr7
from rw119.common import RW, ROOT, check, load, mark, packed, parse, read, sha
from rw119.semantic.release import PIN
from rw119.semantic.scoring import Round
from rw119.test_fr7 import fixture
from runner import dependencies, evaluate, provision, runtime, semantic


class Runner(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.task = next(t for t in fr7.tasks() if t['a_id'] == 'R-001')
        cls.history = dict(schema=fr.SCHEMA, suite=PIN, run=mark('offline-test'),
                           submissions=[fixture(cls.task)])
        cls.trial = Round(cls.history)

    def test_defaults(self):
        def invoke(path, *args):
            return parse(subprocess.check_output([sys.executable, '-IB', str(path), *args], cwd=ROOT))
        self.assertEqual(invoke(RW/'dataset.py', 'summary')['default_scorer'], 'fr-8')
        self.assertEqual(invoke(RW/'dataset.py', 'suite')['suite'], PIN)
        self.assertEqual(invoke(RW/'dataset_fr8.py', 'suite')['suite'], PIN)
        self.assertEqual(invoke(RW/'dataset_fr7.py', 'suite')['suite'], fr7.PIN)
        self.assertEqual(invoke(RW/'dataset.py', 'suite', '--release', 'fr-7')['suite'], fr7.PIN)
        old = ROOT/'evaluation/execution/repair/score.py'
        self.assertEqual(invoke(old, 'suite')['suite'], PIN)
        self.assertEqual(invoke(old, 'suite', '--release', 'fr-7')['suite'], fr7.PIN)

    def test_coverage_and_locks(self):
        self.assertEqual(semantic.verify()['subchecks'], 251)
        packages = provision.packages()
        self.assertEqual(packages[provision.XARGO], provision.XARGO_HASH)
        self.assertEqual(len(packages), 611)
        with self.assertRaises(ValueError):
            dependencies.locked(b'[[package]]\nname = "../bad"\nversion = "1"\nsource = "git"\n')

    def test_candidate_bytes_and_scope(self):
        item, = self.trial.changed_cases(self.trial.request)
        row, edits = item
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            evaluate.materialize(root/'src', row, edits)
            self.assertEqual(evaluate.source_tree(root/'src'), row['source'])
            for name, content in edits.items():
                self.assertEqual(read(root/'src'/name), content)
            with self.assertRaises(ValueError):
                evaluate.materialize(root/'changed', row, dict(edits, extra=b'?'))

    def test_no_patch_is_not_an_unmeasured_patch(self):
        env = dict(self.history, submissions=[dict(a_id=i, state='no_patch', method_receipt=mark(i))
                                              for i in self.trial.tasks])
        trial = Round(env)
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp).resolve()
            doc = dict(schema=fr.SCHEMA, run=trial.run, suite=PIN, request=mark(trial.request), observations=[])
            pin = evaluate.put(store/'manifest.json', doc)
            full, part = evaluate.reports(trial, store, pin)
            self.assertEqual((full['rate'], part['semantic_rate'], part['reported_components']), (0, 0, 0))
            with self.assertRaises(ValueError):
                evaluate.reports(self.trial, store, pin)

    def test_missing_targets_and_semantics(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Path(temp).resolve()
            doc = dict(schema=fr.SCHEMA, suite=PIN, run=self.trial.run,
                       request=mark(self.trial.request), observations=[])
            pin = evaluate.put(store/'manifest.json', doc)
            full, part = evaluate.reports(self.trial, store, pin)
            self.assertIsNone(full['rate'])
            self.assertIsNone(part['semantic_rate'])
            self.assertEqual(len(part['unresolved']), 119)
            with self.assertRaises(ValueError):
                evaluate.reports(self.trial, store, mark('another-pin'))

    def test_external_target_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            src = Path(temp).resolve()
            dst = src/'dst'
            dst.mkdir()
            item = self.trial.request['requests'][0]
            req = next(q for q in item['requirements'] if q['kind'] == 'target')
            report = runtime.capture(src,b'no measurement')
            data = {k: item[k] for k in ('a_id','source','trial','task')}
            data.update(slot=req['slot'], binding=req['binding'], measurement=dict(state='not_run', report=report))
            doc = dict(schema=fr.SCHEMA, suite=PIN, run=self.trial.run,
                       request=mark(self.trial.request), observations=[data])

            def validate():
                blob = packed(doc)
                (src/'manifest.json').write_bytes(blob)
                return evaluate.external_targets(self.trial, src, sha(blob), dst)

            self.assertEqual(len(validate()), 1)
            self.assertEqual(read(dst/'objects'/report),b'no measurement')
            data['trial'] = mark('unrelated candidate')
            with self.assertRaises(ValueError):
                validate()
            data.update(slot='heldout', trial=item['trial'])
            with self.assertRaises(ValueError):
                validate()


if __name__ == '__main__':
    unittest.main()
