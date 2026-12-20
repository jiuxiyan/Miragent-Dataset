"""Static checks only, using pinned old archive inputs or disposable dummy files."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as view


class TestVisibility(unittest.TestCase):
    def test_public_recompute(self):
        data=view.results()
        for k,b in data.items():
            self.assertEqual((view.HERE/k).read_bytes(),b)
        self.assertEqual(len(view.cases()),4)
        self.assertTrue(all(r['decision']=='hold' for r in view.cases()))

    def test_preserve_offsets_and_permission(self):
        b='text 你好\r\nmore\n'.encode()
        r=view.blank(b)
        self.assertEqual(len(r),len(b))
        self.assertEqual(r.count(b'\r\n'),1)
        with self.assertRaises(ValueError):
            view.compile_view('A-119','F00','a.rs',b'// Copyright https://example.org\n')

    def test_unclosed_fence(self):
        with self.assertRaises(ValueError):
            view.compile_view('A-119','F00','a.rs',b'/// ~~~rust\n/// not closed\n')

    def test_unrecognized_module(self):
        with self.assertRaises(ValueError):
            view.compile_view('A-075','F08','src/ordinary.rs',b'fn harmless() {}')

    def test_indirect_input(self):
        with self.assertRaises(ValueError):
            view.view_bytes({'fake':{'src/../audit.rs':b'no'}})

    def test_exact_and_partial_overlap(self):
        block=b' let some = 1+1+1+1+1+1+1+1+1+1+1; '
        a=b'fn main() {'+block+b'x.f();}'
        b=b'fn main() {'+block+b'y.g();}'
        for other in (a,b):
            with self.assertRaises(ValueError):
                view.comparison(a,other,{})

    def test_held_integrity(self):
        expected={Path('unit/src/item.rs'):b'// test fixture\n'}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()/'held'
            view.write_private(root,expected)
            with self.assertRaises(ValueError):
                view.write_private(root,expected)
            item=root/'unit/src/item.rs'
            extra=root/'extra'
            extra.write_text('other')
            with self.assertRaises(ValueError):
                view.inspect_private(root,expected)
            extra.unlink()
            item.write_text('changed')
            with self.assertRaises(ValueError):
                view.inspect_private(root,expected)

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()/'held'
            root.mkdir()
            (root/'pointer').symlink_to(root)
            with self.assertRaises(ValueError):
                view.inspect_private(root,{})


if __name__=='__main__':
    unittest.main()
