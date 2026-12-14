"""Read-only metadata tests with synthetic edits held in memory."""
from pathlib import Path
import copy
import importlib.util
import json
import sys
import unittest

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
spec=importlib.util.spec_from_file_location('p53_compat_audit',D/'audit.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
from screen import mask_view,vis


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipts=json.loads((D/'receipts.json').read_bytes())

    def change(self,i,s,**edits):
        obj=copy.deepcopy(self.receipts)
        item=next(r for r in obj['rows'] if r['a_id']==i and r['side']==s)
        item.update(edits)
        with self.assertRaises(ValueError):
            audit.validate(obj)

    def test_disagreement_held(self):
        self.change('A-036','reference',matched=True)

    def test_client_interchange(self):
        self.change('A-005','reference',adapt=False)

    def test_feature_mismatch(self):
        self.change('A-042','old',active={'lz4_flex':['std'],'client':[]})

    def test_same_id_wrong_tree(self):
        self.change('A-008','old',subject_tree_sha256='0'*64)

    def test_reused_receipt(self):
        v=self.receipts['rows'][0]['receipt_sha256']
        self.change('A-084','reference',repeat_sha256=v)

    def test_missing_repeat(self):
        self.change('A-118','old',repeat_sha256=None,repeat_ms=None)

    def test_namespacing(self):
        s=audit.scenarios(self.receipts)
        self.assertEqual(len(set(r['scenario_id'] for r in s)),6)
        self.assertEqual([r['a_id'] for r in s if r['observations']!='matched'],['A-036'])

    def test_context_preserved(self):
        source=b'/// API contract\n/// ```\n/// demo();\n/// ```\npub fn example() {}\n#[test]\nfn verifies() { let _ = "}"; }\n'
        censored,summary=mask_view(source)
        self.assertEqual((summary['examples_removed'],summary['separate_tests']),(1,1))
        self.assertEqual((len(source),source.count(b'\n')),(len(censored),censored.count(b'\n')))
        self.assertIn(b'/// API contract',censored)
        self.assertIn(b'pub fn example() {}',censored)
        self.assertNotIn(b'demo()',censored)
        self.assertNotIn(b'verifies()',censored)

    def test_do_not_remove_literal_or_license(self):
        for test in (b'const TEXT: &str="https://invalid.example";', b'// license https://invalid.example'):
            with self.assertRaises(ValueError):
                mask_view(test)

    def test_unexpected_unclosed_text(self):
        with self.assertRaises(ValueError):
            mask_view(b'/// ```\n/// demo();\n')


if __name__=='__main__':
    unittest.main()
