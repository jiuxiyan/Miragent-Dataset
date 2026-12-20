"""Tiny archive-only tests with invented paths. No filesystem or Cargo access."""
import unittest
from pathlib import Path
from tree_evidence import declared_local_files

class Inputs(unittest.TestCase):
    def identify(self,s):
        return declared_local_files(s,Path('/proof/subject'),Path('/proof/client/target/item.rmeta'),
                                    {'src/code.rs':'one','text.md':'two','support/read.rs':'three'})
    prefix=b'/proof/client/target/item.rmeta: '
    def test_normalized_read(self):
        self.assertEqual(self.identify(self.prefix+b'/proof/subject/src/../text.md'),{'text.md':'two'})
    def test_used_file(self):
        self.assertEqual(self.identify(self.prefix+b'/proof/subject/src/code.rs /proof/subject/text.md'),
                     {'src/code.rs':'one','text.md':'two'})
    def test_escape(self):
        for name in (b'../subject/text.md',b'./src/../../subject/text.md',b'src/../../../subject/text.md'):
            with self.assertRaises(ValueError):self.identify(self.prefix+b'/proof/subject/'+name)
    def test_missing_folder(self):
        with self.assertRaises(ValueError):self.identify(self.prefix+b'/proof/subject/absent/../text.md')
    def test_file_parent(self):
        with self.assertRaises(ValueError):self.identify(self.prefix+b'/proof/subject/text.md/../text.md')
    def test_other_root(self):
        with self.assertRaises(ValueError):self.identify(self.prefix+b'/proof/else/text.md')
    def test_duplicate_target(self):
        with self.assertRaises(ValueError):self.identify((self.prefix+b'/proof/subject/text.md\n')*2)
    def test_missing_target(self):
        with self.assertRaises(ValueError):self.identify(b'/proof/other: /proof/subject/text.md')
if __name__=='__main__':unittest.main()
