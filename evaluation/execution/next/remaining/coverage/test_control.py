import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import control


class Tests(unittest.TestCase):
    def setUp(self):
        self.reports=json.loads((control.P/"receipts.json").read_bytes())
        self.row=self.reports[0]["rows"][0]

    def reject(self):
        with self.assertRaises(ValueError):
            control.check(self.reports)

    def test_approved_scope(self):
        self.assertEqual(8,len(self.reports[0]["rows"]))
        control.check(self.reports)

    def test_duplicate_run(self):
        self.reports[1]=self.reports[0]
        self.reject()

    def test_bad_lock(self):
        self.row["lock_sha256"]="0"*64
        self.reject()

    def test_bad_observation(self):
        self.row["stdout"]="0"
        self.reject()

    def test_incomplete(self):
        self.row["phases"].pop()
        self.reject()

    def test_bad_features(self):
        self.row["features"].append("extra")
        self.reject()

    def test_extraneous_approval(self):
        self.reports[1]["approved"]=True
        self.reject()

    def test_wrong_case(self):
        self.row["a_id"]="A-089"
        self.reject()


if __name__=="__main__":
    unittest.main()
