"""Negative checks for isolation, immutable release files and safe input handoff."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import splits, delivery, fr7, projection
from rw119.common import DELIVERY, csvbytes, ids, mark, read, sha


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = splits.maps()

    def test_changed_public_data(self):
        mask = fr7.masks('A-001')
        archive = projection.SOURCES / projection.archives()['A-001']
        visible = projection.INPUTS / 'A-001' / next(iter(mask['masks']))
        for selected in (archive, visible):
            with patch.object(projection, 'read', lambda p: read(p) + (b' ' if p == selected else b'')):
                with self.assertRaises(ValueError):
                    projection.project(mask)

    def test_only_archive_path_can_be_migrated(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve() / DELIVERY.name
            folder.mkdir()
            changed = read(DELIVERY / 'tasks.jsonl').replace(b'"A-001"', b'"A-002"', 1)
            (folder / 'tasks.jsonl').write_bytes(changed)
            with self.assertRaises(ValueError):
                delivery.original_table(folder)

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
                    splits.external(path, 'crate')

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


if __name__ == '__main__':
    unittest.main()
