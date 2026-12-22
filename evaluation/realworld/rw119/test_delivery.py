"""Negative checks for isolation, immutable release files and safe input handoff."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import splits, delivery, fr7, projection
from rw119.common import series, DELIVERY, csvbytes, ids, mark, read, sha


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = splits.maps()

    def test_english_views(self):
        from rw119.edit_core import restore_edit
        localized = 0
        for i in ('R-028', 'R-037'):
            row = fr7.masks(i)
            boundary, views, _, originals = projection.project(row)
            for name, view in views.items():
                base = originals[name]
                masked = projection.hide(base, row['masks'][name])
                record = boundary['files'][name]
                self.assertEqual(record['editable'], projection.ranges(base, masked))
                self.assertEqual(restore_edit(record, base, view, view), base)
                if view != masked:
                    localized += 1
                    self.assertTrue(view.isascii())
                    path = projection.INPUTS / i / name
                    with patch.object(projection, 'read', lambda p: read(p) + (b' ' if p == path else b'')):
                        with self.assertRaisesRegex(ValueError, 'English projection'):
                            projection.project(row)
                if i == 'R-028' and name == 'src/fast_thread_pool/pool.rs':
                    edited = view.replace(b'shared_threads.push', b'shared_threads .push', 1)
                    self.assertNotEqual(edited, view)
                    expected = base.split(b'\n')
                    for n in (116, 130, 141, 158, 184, 185):
                        expected[n - 1] = edited.split(b'\n')[n - 1]
                    self.assertEqual(restore_edit(record, base, view, edited), b'\n'.join(expected))
        self.assertEqual(localized, 25)

    def test_changed_public_data(self):
        mask = fr7.masks('R-001')
        archive = projection.SOURCES / projection.archives()['R-001']
        visible = projection.INPUTS / 'R-001' / next(iter(mask['masks']))
        for selected in (archive, visible):
            with patch.object(projection, 'read', lambda p: read(p) + (b' ' if p == selected else b'')):
                with self.assertRaises(ValueError):
                    projection.project(mask)

    def test_release_table_is_pinned(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp).resolve() / DELIVERY.name
            folder.mkdir()
            changed = read(DELIVERY / 'tasks.jsonl').replace(b'"R-001"', b'"R-002"', 1)
            (folder / 'tasks.jsonl').write_bytes(changed)
            with self.assertRaises(ValueError):
                delivery.original_table(folder)

    def test_numbering_and_cohorts(self):
        self.assertEqual(list(self.rows), [f'R-{k:03d}' for k in range(1, 120)])
        self.assertEqual((series('R-090'), series('R-091')), ('A', 'L'))
        for i in ('R-000', 'R-120', 'R-1', 'R-0010', 'R-01x', 'r-019', None):
            with self.assertRaises(ValueError):
                series(i)

    def test_split_transitivity_and_closure(self):
        assignment = {i: str(v['fold']) for i, v in self.rows.items()}
        self.assertEqual(sorted(splits.validate(self.rows, assignment).values()), [23, 24, 24, 24, 24])
        for i, j in [('R-092', 'R-094'), ('R-100', 'R-101'), ('R-106', 'R-107'),
                     ('R-001', 'R-103'), ('R-079', 'R-098')]:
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
            for invalid in (base[:-1], base + base[:1], base + [dict(a_id='R-000', split='train')],
                            base[:-1] + [dict(a_id=base[-1]['a_id'], split='')]):
                path.write_bytes(csvbytes(invalid))
                with self.assertRaises(ValueError):
                    splits.external(path, 'crate')

    def test_export_isolated_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp).resolve() / 'inputs'
            for invalid in (['R-000'], ['R-001', 'R-001'], ['R-105', '../not-a-task']):
                with self.assertRaises(ValueError):
                    delivery.export(out, invalid)
                self.assertFalse(out.exists())
            chosen = ['R-001', 'R-105']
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
                delivery.export(out, ['R-001'])


if __name__ == '__main__':
    unittest.main()
