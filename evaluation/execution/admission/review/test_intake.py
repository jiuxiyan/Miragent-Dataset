"""Temporary local input only. No production dossier or decision is edited."""
import tempfile
import unittest
from pathlib import Path
from intake import fetch, contract, record, sha, encoded, fingerprint, VERSION, bind


class InputTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d=Path(t.name)
        self.raw=b'{"label": "demo"}'
        (self.d/'input').write_bytes(self.raw)
        self.ref=dict(file='input',sha256=sha(self.raw))

    def test_pinned(self):
        self.assertEqual(fetch(self.d,self.ref),({"label":"demo"},sha(self.raw)))

    def test_changed(self):
        (self.d/'input').write_bytes(b"{}")
        with self.assertRaises(ValueError):fetch(self.d,self.ref)

    def test_indirect(self):
        (self.d/'link').symlink_to('input')
        for name in ('link','../input','/input'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                fetch(self.d,dict(self.ref,file=name))

    def test_duplicate(self):
        raw=b'{"a":1,"a":0}'
        (self.d/'input').write_bytes(raw)
        with self.assertRaises(ValueError):fetch(self.d,dict(self.ref,sha256=sha(raw)))

    def test_ambiguous_assertion(self):
        sample=dict(scenario_id="demo",assertion="ok",receipt=self.ref)
        data=dict(legal_controls=[sample],hidden_regressions=[sample,sample])
        self.assertEqual(contract(data,"demo","legal_control"),(fingerprint("ok"),sha(self.raw)))
        with self.assertRaises(ValueError):contract(data,"demo","private_regression")

    def test_unsigned_or_wrong_version(self):
        task=dict(a_id="DEMO",case_id="EXAMPLE",track="compile",source_sha256="1"*64,
                  reference_sha256="2"*64,isolation_group="DEMO")
        sample=dict(bind(task,{},VERSION),signed_off=False)
        for rec in (sample,dict(sample,signed_off=True,version="other")):
            (self.d/'decision.json').write_bytes(encoded(rec))
            with self.assertRaises(ValueError):record(self.d,task,{},{})


if __name__=="__main__":unittest.main()
