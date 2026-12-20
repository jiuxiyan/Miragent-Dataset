"""A120 snapshot invariants and synthetic counterexamples. No Rust or network access."""
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from parent_manifest import endpoints, read_csv, unique
from recover import (EMPTY, FILES, RESULT, checked_file, member_name, project_views,
                     roles_of, read_member, sha, csv_bytes)
from zipfile import ZipFile
import io


class Recovery(unittest.TestCase):
    def test_identity_and_partition(self):
        cases,table=endpoints()
        items=read_csv(RESULT/"cases.csv")
        keyed=unique(items,"case_id")
        self.assertEqual(set(table),set(keyed))
        self.assertEqual(len(items),120)
        for c in cases:
            item=keyed[c["case_id"]]
            for key in ("a_id","track","split_group","crate","version"):
                self.assertEqual(item[key],c[key])
            self.assertEqual(item["recovery"]=="v1",bool(c["harness_projects"]))
        self.assertEqual(Counter(i["recovery"] for i in items),
                         {"v1":51,"project":62,"missing":6,"builder_record":1})
        self.assertEqual({i["a_id"] for i in items if i["recovery"]=="missing"},
                         {"A-002","A-004","A-028","A-039","A-040","A-041"})
        self.assertEqual([i["a_id"] for i in items if i["recovery"]=="builder_record"],["A-045"])
        self.assertEqual(sum(bool(int(i["project_views"])) for i in items),113)
        self.assertEqual(sum(bool(int(i["entry_hashes"])) for i in items),114)
        self.assertEqual(sum(i["reported_project"]=="True" for i in items),101)
        self.assertEqual(sum(i["reported_entry"]=="True" for i in items),113)

    def test_priority_and_status(self):
        cases=read_csv(RESULT/"cases.csv")
        queue=read_csv(RESULT/"review-queue.csv")
        expected=[r for r in cases if r["track"]=="runtime" and all(int(r[k])>0 for k in
                  ["project_views","ub_log_hashes","fixed_arm_hashes","distinct_from_entries"])]
        self.assertEqual(queue,expected)
        self.assertEqual((len(queue),len({r["split_group"] for r in queue})),(49,46))
        self.assertEqual(sum(r["reference_legal_control"]=="matched" for r in queue),8)
        self.assertTrue(all(r["eligible"]=="no" and r["target_pair_replay"]=="not_run" for r in cases))
        self.assertEqual(read_csv(RESULT/"scored.csv"),[])
        self.assertEqual({r["a_id"] for r in cases if int(r["functional_hashes"]) and
                          not int(r["distinct_from_entries"])},{"A-092","A-103","A-104"})

    def test_reference_assignment(self):
        cases,table=endpoints()
        refs=unique(read_csv(RESULT/"reference-archives.csv"),"case_id")
        self.assertEqual(set(refs),set(table))
        for k,t in table.items():
            r=refs[k]
            self.assertEqual((r["endpoint"],r["sha256"],r["fixed_version"]),
                             (t["reference_endpoint"],t["reference_sha256"],t["fixed_version"]))
        self.assertEqual(len({r["sha256"] for r in refs.values()}),116)
        self.assertEqual(Counter(r["origin"] for r in refs.values()),
                         dict(same_case_label=46,same_case_digest=17,release_digest=50,supplement=7))

    def test_volume_and_correction_counts(self):
        v=read_csv(RESULT/"volumes.csv")
        self.assertEqual(set(unique(v,"name")),FILES)
        self.assertEqual(sum(int(r["bytes"]) for r in v),7653065136)
        self.assertEqual(sum(int(r["originals"]) for r in v),431)
        self.assertEqual(sum(int(r["members"]) for r in v),76356)
        corr=unique(read_csv(RESULT/"corrections.csv"),"a_id")
        self.assertEqual(Counter(r["basis"] for r in corr.values()),
                         dict(paired_digest=10,parent_paths=1,pinned_jobs=1,builder_receipts=1))
        for r in read_csv(RESULT/"cases.csv"):
            self.assertEqual(r["evidence_basis"],corr.get(r["a_id"],{}).get("basis","inventory"))
        self.assertEqual(sum("metadata_bound" in r["direct_checks"] for r in read_csv(RESULT/"cases.csv")),49)

    def test_no_empty_or_cross_archive_entry(self):
        self.assertFalse(roles_of([("id","n",EMPTY,("harness_entry",),"method",False)])["harness_entry"])
        rec=[("a","project/src/lib.rs","a",("harness_entry",),"method",False),
             ("b","project/Cargo.toml","b",("environment",),"method",False),
             ("a","other/Cargo.toml","c",("environment",),"method",False)]
        self.assertEqual(project_views({},rec,{}),[])

    def test_reject_pointer_and_traversal(self):
        for s in ("", "/tmp/file", "x/../../f", "x/./y", "a//b", "a\\b"):
            with self.assertRaises(ValueError):
                member_name(s)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"audit"
            p.write_bytes(b"version https://git-lfs.github.com/spec/v1\n")
            with self.assertRaises(ValueError):
                checked_file(p,sha(p.read_bytes()))

    def test_member_tampering(self):
        data=io.BytesIO()
        with ZipFile(data,"w") as z:
            z.writestr("tiny",b"abc")
        with ZipFile(data) as z:
            self.assertEqual(read_member(z,"tiny",3,sha(b"abc")),b"abc")
            for size,h in ((2,sha(b"abc")),(3,sha(b"bad"))):
                with self.assertRaises(ValueError):
                    read_member(z,"tiny",size,h)


if __name__=="__main__":
    unittest.main()
