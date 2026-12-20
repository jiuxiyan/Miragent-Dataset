"""Offline consistency and rejection tests for the supplementary evidence."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rw119.common import DELIVERY, ids
from rw119.semantic.baseline import freeze, goals
from rw119.semantic.design import design
from rw119.semantic.controls import PILOT, generate, transcript, validate_pair
from rw119.semantic.calibration import CALIBRATION, validate


class SemanticControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = ids(DELIVERY / 'tasks.jsonl')
        cls.plan = design()
        cls.pairs = generate(PILOT)

    def test_scope(self):
        self.assertEqual(freeze()['counts']['semantic_components'], 124)
        refs = [b for r in self.plan for b in r['bindings']]
        self.assertEqual(len(self.plan), 172)
        self.assertEqual(len(set(refs)), 456)
        self.assertCountEqual(refs, [x for t in self.tasks.values() for x in t['bindings']])
        self.assertEqual(sum(len(g) > 1 for g in goals().values()), 31)

    def test_counts(self):
        evidence = validate(CALIBRATION)
        self.assertEqual((evidence['tasks'], evidence['registered_goals'],
                          evidence['positive_processes'], evidence['detected']), (10, 15, 60, 30))

    def test_pilot_pairs(self):
        for p in self.pairs:
            i = p['a_id']
            task = self.tasks[i]
            checks = [q['check'] for q in self.plan if q['a_id'] == i]
            validate_pair(task, checks, p)
            for change in (
                    lambda x: x.update(a_id='A-000'),
                    lambda x: x['client_plan'].update(client='0'*64),
                    lambda x: x['old'].update(tree=x['reference']['tree']),
                    lambda x: x['reference'].update(after_tree=x['old']['tree']),
                    lambda x: x['reference'].update(client='1'*64),
                    lambda x: x['old'].update(plan=[]),
                    lambda x: x['reference']['build'].update(code=101),
                    lambda x: x['old'].update(profile='2'*64),
                    lambda x: x['old']['observations'].pop(),
                    lambda x: x['old']['observations'].append(x['old']['observations'][0]),
                    lambda x: x['old']['observations'][1].update(role='positive-1'),
                    lambda x: x['old']['observations'][2].update(code=False),
                    lambda x: x['old']['observations'][0].update(stdout='f'*64),
                    lambda x: x['old']['observations'][3].update(arguments=[]),
                    lambda x: x['old']['observations'][3].update(code=0)):
                trial = deepcopy(p)
                change(trial)
                with self.subTest(task=i, mutation=change.__code__.co_firstlineno), self.assertRaises(ValueError):
                    validate_pair(task, checks, trial)

    def test_streams(self):
        good = b'ok\t1\tfirst\nok\t2\tsecond\n'
        rows = transcript(0, good, b'', 2)
        for output in (b'', good[:-1], rows[1], good+rows[0], rows[1]+rows[0], rows[0]*2,
                       b'ok\t1\t\n'+rows[1], b'success\n', good+b'\n'):
            with self.assertRaises(ValueError):
                transcript(0, output, b'', 2)
        for status in (False, -1, 71, 101):
            with self.assertRaises(ValueError):
                transcript(status, good, b'', 2)
        with self.assertRaises(ValueError):
            transcript(0, good, b'unexpected\n', 2)
        bad = b'mismatch\t2\tchanged\n'
        self.assertEqual(transcript(71, rows[0], bad, 2, 2, rows), bad)
        for status, prefix, err in [(0, rows[0], bad), (101, rows[0], bad), (71, b'', bad),
                                    (71, rows[1], bad), (71, rows[0], b'mismatch\t1\tchanged\n'),
                                    (71, rows[0], b'mismatch\t2\tsecond\n'), (71, rows[0], bad*2),
                                    (71, rows[0], b'timeout\n')]:
            with self.assertRaises(ValueError):
                transcript(status, prefix, err, 2, 2, rows)


if __name__ == '__main__':
    unittest.main()
