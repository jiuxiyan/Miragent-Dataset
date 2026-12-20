import json
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit


class Verification(unittest.TestCase):
    def setUp(self):
        self.src=audit.inputs()
        self.data=json.loads((audit.P/"receipts.json").read_bytes())
        self.first=self.data["rows"][0]

    def reject(self):
        with self.assertRaises(ValueError):
            audit.verify(self.data,self.src)

    def test_valid(self):
        audit.verify(self.data,self.src)
        self.assertEqual(150,sum(r["depinfo_files"] for r in self.data["rows"]))

    def test_partial_repeat(self):
        self.first["runs"].pop()
        self.reject()

    def test_mixed_archive(self):
        self.first["archive_sha256"]=self.data["rows"][1]["archive_sha256"]
        self.reject()

    def test_wrong_client(self):
        self.first["control_sha256"]="0"*64
        self.reject()

    def test_duplicate(self):
        self.first["runs"][1]=self.first["runs"][0]
        self.reject()

    def test_profile_alias(self):
        self.data["rows"][-1]["profile"]="dev"
        self.reject()

    def test_changed_features(self):
        self.first["active"]["claxon"]["features"].append("unrelated")
        self.reject()

    def test_missing_output(self):
        self.first["miri_output_sha256"]="0"*64
        self.reject()

    def test_failed_phase(self):
        self.first["exit_codes"][1]=1
        self.reject()

    def test_extra_depfile(self):
        rows=[["src/lib.rs","0"*64],["src/../../other","1"*64]]
        x=dict(a_id="A-068",depinfo_files=2,depinfo_data=rows,depinfo_sha256=audit.digest(audit.compact(rows)))
        with self.assertRaises(ValueError):
            audit.project_sources(x,dict(rows))


if __name__=="__main__":
    unittest.main()
