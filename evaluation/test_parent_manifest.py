"""Unit tests use the public inventory and synthetic rows, never the private parent."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from parent_manifest import endpoints, link, pointer, references, release_checks, unique


class ParentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.table=endpoints()

    def test_all_pairs(self):
        self.assertEqual(len(self.cases),120)
        for k in ("source_sha256","reference_sha256"):
            self.assertEqual(len({x[k] for x in self.table.values()}),116)
        self.assertEqual(sum(not t["fixed_version"] for t in self.table.values()),9)

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            unique([{"id":"a"},{"id":"a"}],"id")

    def test_version_list_is_not_positional(self):
        record={"published_archive_checks":[{"version":"2","archive_sha256":"d"*64},
                                            {"version":"1","sha256":"f"*64}]}
        self.assertEqual(release_checks(record,"1")[0][1],"f"*64)
        with self.assertRaises(ValueError):
            release_checks(record,"3")

    def test_conflict(self):
        record={"published_archive_checks":{"1":{"archive_sha256":"1"*64}},
                "package_releases":{"1":{"sha256":"2"*64}}}
        with self.assertRaises(ValueError):
            release_checks(record,"1")

    def test_shared_sources_are_not_join_keys(self):
        c=self.cases[39]
        self.assertEqual(c["source_sha256"],self.cases[40]["source_sha256"])
        t=self.table[c["case_id"]]
        row={"case_id":c["case_id"],"crate_name":c["crate"],"snapshot_batch":c["snapshot_batch"],
             "vulnerable_validation_version":c["version"],"fixed_validation_version":c["reference_endpoint"],
             "main_set_frozen":False,"repair_input_included":True,"repair_input_staged":False,
             "package_releases":{c["version"]:{"sha256":t["source_sha256"]},
                                  c["reference_endpoint"]:{"sha256":t["reference_sha256"]}}}
        result=link(c,row,1,t)
        self.assertIsNone(result["fixed_version"])
        self.assertTrue(result["historical_input_included"])
        self.assertFalse(result["historical_input_staged"])
        with self.assertRaises(ValueError):
            link(self.cases[40],row,1,t)

    def test_clean_historical_prefix(self):
        self.assertEqual(pointer("/tmp/example/batch-003/cases/abc"),"batch-003/cases/abc")
        self.assertEqual(pointer("/home/example/output/miragent/batch-20261001-002/x"),
                         "batch-20261001-002/x")

    def test_archive_digest_and_shared_file(self):
        c1,c2=self.cases[39:41]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            name=c1["crate"]+"-"+c1["reference_endpoint"]+".crate"
            self.assertEqual(references(root,[c1,c2],self.table),[])
            (root/name).write_bytes(b"unit test only")
            with self.assertRaises(ValueError):
                references(root,[c1,c2],self.table)
            fake={c["case_id"]:{"reference_sha256":hashlib.sha256(b"unit test only").hexdigest()}
                  for c in [c1,c2]}
            self.assertEqual(len(references(root,[c1,c2],fake)),2)


if __name__=="__main__":
    unittest.main()
