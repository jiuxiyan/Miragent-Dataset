"""Small offline checks. No access to private evidence is required."""
import csv
import importlib.util
import json
from collections import Counter
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('material_audit', HERE / 'audit.py')
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class AuditTest(unittest.TestCase):
    def test_control_needs_distinct_digest_and_owner(self):
        links = {'a': {('target', 't', 'x', 'a'), ('legal', 't', 'x', 'a'),
                       ('legal', 'f', 'x', 'a'), ('legal', 'z', 'x', ''),
                       ('legal', 'g', 'y', 'a'), ('legal', 'b', 'x', 'b')}}
        owners = {h: {'a'} for h in 'tfzgb'}
        self.assertEqual(audit.inspect_links('a', links, owners, {'t'}, {('x', 'f')}), (1, 1, 0, 1))
        owners['t'].add('b')
        self.assertEqual(audit.inspect_links('a', links, owners, {'t'}, {('x', 'f')}), (0, 0, 1, 0))

    def test_log_markers(self):
        self.assertTrue(audit.is_ui('tests/ui/example.stderr'))
        self.assertFalse(audit.is_ui('results/run.stderr'))
        self.assertTrue(audit.ref_version('example-1.10.1.log', '1.10.1'))
        self.assertFalse(audit.ref_version('example-1.10.10.log', '1.10.1'))
        self.assertFalse(audit.ref_version('example-11.10.1.log', '1.10.1'))

    def test_unsupported_inference_rejected(self):
        with self.assertRaises(ValueError):
            audit.classify('A-084', 'M1', Counter(), set(), 0, 0, 5, 6, 0)
        with self.assertRaises(ValueError):
            audit.classify('A-025', 'M4', Counter({('reference', 'target', 'rc0'): 3}), set(), 1, 0, 0, 0, 0)

    def test_queue_and_receipts(self):
        cases = audit.table(HERE / 'cases.csv')
        records = audit.table(HERE / 'receipts.csv')
        summary = json.loads((HERE / 'summary.json').read_text())
        self.assertEqual(Counter(r['batch'] for r in cases), audit.BATCH)
        self.assertEqual(len({r['a_id'] for r in cases}), 67)
        self.assertEqual({r['decision'] for r in cases}, {'暂缓'})
        self.assertEqual(summary['admitted'], 0)
        self.assertEqual(summary['new_target_executions'], 0)
        self.assertEqual(summary['receipt_objects'], len({r['receipt_sha256'] for r in records}))
        self.assertEqual(summary['receipt_records'], sum(int(r['rows']) for r in records))
        self.assertEqual(len({tuple(r.items()) for r in records}), len(records))
        for r in cases:
            self.assertEqual(int(r['receipt_rows']), sum(int(x['rows']) for x in records if x['a_id'] == r['a_id']))
        self.assertEqual(set(r['a_id'] for r in cases if r['level'] == 'ambiguous'),
                         {'A-028', 'A-039', 'A-111'})
        self.assertEqual({r['a_id'] for r in records if r['endpoint'] == 'old_overlay'},
                         {'A-035', 'A-055', 'A-100'})


if __name__ == '__main__':
    unittest.main()
