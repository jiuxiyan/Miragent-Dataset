"""Negative checks for isolation, immutable release files and safe input handoff."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import splits, delivery
from rw119.common import (DELIVERY, Snapshot, csvbytes, ids, index, mark, read, records, sha, table,
                          verify_files)


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = Snapshot()
        cls.rows = splits.maps(cls.snapshot)

    def test_split_transitivity_and_closure(self):
        assignment = {i: str(v['fold']) for i, v in self.rows.items()}
        self.assertEqual(sorted(splits.validate(self.rows, assignment).values()), [23, 24, 24, 24, 24])
        for i, j in [('L-006', 'L-008'), ('L-023', 'L-024'), ('L-040', 'L-041'),
                     ('A-001', 'L-030'), ('A-108', 'L-016')]:
            self.assertEqual(self.rows[i]['source_unit'], self.rows[j]['source_unit'])
            for policy in ('source', 'crate'):
                with self.assertRaises(ValueError):
                    splits.validate(self.rows, {**assignment, i: 'other'}, policy)
        source = {i: r['source_unit'] for i, r in self.rows.items()}
        self.assertEqual(len(splits.validate(self.rows, source, 'source')), 107)
        with self.assertRaises(ValueError):
            splits.validate(self.rows, source, 'crate')

    def test_bad_assignments(self):
        base = [dict(a_id=i, split='test') for i in self.rows]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / 'split.csv'
            for invalid in (base[:-1], base + base[:1], base + [dict(a_id='L-002', split='train')],
                            base[:-1] + [dict(a_id=base[-1]['a_id'], split='')]):
                path.write_bytes(csvbytes(invalid))
                with self.assertRaises(ValueError):
                    splits.external(self.snapshot, path, 'crate')

    def test_export_isolated_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp).resolve() / 'inputs'
            for invalid in (['L-002'], ['A-001', 'A-001'], ['L-038', '../not-a-task']):
                with self.assertRaises(ValueError):
                    delivery.export(out, invalid)
                self.assertFalse(out.exists())
            chosen = ['A-001', 'L-038']
            sub = out.parent / 'checkout'
            sub.mkdir()
            delivery.export(sub / '..' / out.name, chosen)
            catalog = ids(DELIVERY / 'tasks.jsonl')
            self.assertEqual(sorted(p.name for p in out.iterdir()), chosen)
            for i in chosen:
                files = {p.relative_to(out/i).as_posix(): sha(read(p))
                         for p in (out/i).rglob('*') if p.is_file()}
                self.assertTrue(files and all(n.endswith('.rs') for n in files))
                self.assertEqual(mark(files), catalog[i]['visible_sha256'])
            with self.assertRaises(ValueError):
                delivery.export(out, ['A-001'])

    def test_delivery_changes_are_rejected(self):
        expected = delivery.catalog(self.snapshot)
        verify_files(DELIVERY, expected)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for name, data in expected.items():
                file = root / name
                file.write_bytes(data + b' ')
                with self.assertRaises(ValueError):
                    verify_files(root, {name: data})

    def test_revision_lineage_and_no_ghost_receipt(self):
        current = index(table(DELIVERY / 'requirements.csv'), 'binding')
        before = index(self.snapshot.reqs, 'binding')
        changed = [q for b, q in current.items() if q['candidate_evidence'] != before[b]['candidate_evidence']]
        self.assertEqual(sorted(q['a_id'] for q in changed), ['A-029'] * 2 + ['A-033'] + ['A-036'] * 4)
        live = index(table(delivery.EVIDENCE / 'receipts.csv'), 'digest')
        self.assertEqual(len(live), 3063)
        for i in self.snapshot.l:
            for row in self.snapshot.configs[i]:
                for k in ('old_evidence', 'candidate_evidence'):
                    self.assertEqual(live[row[k]]['a_id'], i)
        auxiliary = ids(delivery.EVIDENCE / 'auxiliary.jsonl')
        changed, = records(delivery.EVIDENCE / 'supersessions.jsonl')
        self.assertNotIn(changed['old'], live)
        self.assertIn(changed['current'], auxiliary['L-032']['supporting'])


if __name__ == '__main__':
    unittest.main()
