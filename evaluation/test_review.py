"""Synthetic private-review checks. No Rust execution or real receipts."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from review import artifact, blank, check, validate
from stage import rows, sha, sums


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases=rows("cases.jsonl")
        cls.c=next(c for c in cls.cases if c["a_id"]=="A-005")
        cls.index=sums()

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.folder=self.root/self.c["a_id"]
        self.folder.mkdir()
        r=blank(self.c)
        r.update(provenance="original",goal="Keep valid behavior",editable_paths=["src/lib.rs"],
                 api_policy="preserve",allowed_outcomes=["normal"],
                 environment=dict(toolchain="fixture",target="fixture",profile="dev",
                                  features=[],flags=[],seeds=[],repetitions=1),
                 witness=self.file("witness"),original_report=self.file("before"),
                 visible_diagnostic=self.file("visible"),
                 legal_controls=[dict(assertion="value equals 42",passed=True,receipt=self.file("control"))],
                 hidden_regressions=[dict(assertion="length unchanged",passed=True,receipt=self.file("hidden"))],
                 review=dict(reviewer="fixture",approved=True,inputs_redacted=True))
        r["baseline"].update(observed="target_ub",target_confirmed=True,
                             bound_source_sha256=self.c["source_sha256"])
        r["reference"].update(observed="normal",receipt=self.file("reference"))
        self.r=r
        self.path=self.folder/"record.json"

    def file(self,name,data=None):
        raw=("mock "+name).encode() if data is None else data
        (self.folder/name).write_bytes(raw)
        return {"file":name,"sha256":sha(raw)}

    def validate(self,r):
        validate(self.c,r,self.folder,self.index)

    def test_all_blank_cases_held(self):
        for c in self.cases:
            folder=self.root/c["a_id"]
            folder.mkdir(exist_ok=True)
            (folder/"record.json").write_text(json.dumps(blank(c)))
        result=check(self.cases,self.root)
        self.assertEqual(result["reviewed_candidates"],[])
        self.assertEqual(set(result["held"]),{c["a_id"] for c in self.cases})
        self.assertEqual(set(result["held"].values()),{"unverified provenance"})

    def test_legacy_normal_record_and_no_implicit_approval(self):
        del self.r["outcome_rules"]
        self.path.write_text(json.dumps(self.r))
        result=check([self.c],self.root)
        self.assertEqual(result["held"],{})
        self.assertEqual(result["reviewed_candidates"][0]["case_id"],self.c["case_id"])
        for key in ("approved","inputs_redacted"):
            r=copy.deepcopy(self.r)
            r["review"][key]=1
            with self.assertRaisesRegex(ValueError,"review incomplete"):
                self.validate(r)

    def test_reject_placeholder_or_empty(self):
        pointer=b"version https://git-lfs.github.com/spec/v1\noid sha256:"+b"0"*64+b"\nsize 65536\n"
        for raw in (b"",b" \n",pointer):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                artifact(self.folder,self.file("placeholder",raw))

    def test_reject_duplicate_bytes_across_roles(self):
        for key in ("witness","visible_diagnostic"):
            r=copy.deepcopy(self.r)
            r[key]=self.file("duplicate",b"mock before")
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"reused"):
                self.validate(r)
        self.r["hidden_regressions"][0]["receipt"]=self.file("duplicate",b"mock control")
        with self.assertRaisesRegex(ValueError,"repeated receipt"):
            self.validate(self.r)

    def test_reject_unbound_or_nonportable_paths(self):
        for name in ("src", "src/missing.rs", "src/../src/lib.rs", "src//lib.rs",
                     "src/./lib.rs", "src/..\\checks", "C:/src/lib.rs"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.validate(dict(self.r,editable_paths=[name]))
        index=dict(self.index)
        index[self.c["source_tree"]+"/src/lib.rs"]="0"*64
        with self.assertRaisesRegex(ValueError,"checksum mismatch"):
            validate(self.c,self.r,self.folder,index)

    def test_symlink_isolation(self):
        (self.folder/"link").symlink_to("before")
        with self.assertRaisesRegex(ValueError,"symlink"):
            artifact(self.folder,dict(self.r["original_report"],file="link"))
        other=self.root/"other"
        other.write_text(json.dumps(self.r))
        self.path.symlink_to(other)
        result=check([self.c],self.root)
        self.assertIn("symlink",result["held"][self.c["a_id"]])
        self.path.unlink()
        self.path.write_text(json.dumps(self.r))
        self.folder.rename(self.root/"other-case")
        self.folder.symlink_to("other-case")
        self.assertIn(self.c["a_id"],check([self.c],self.root)["held"])

    def test_duplicate_json_key_held(self):
        self.path.write_text(json.dumps(self.r).replace('"approved": true','"approved": false, "approved": true'))
        self.assertIn("duplicate",check([self.c],self.root)["held"][self.c["a_id"]])

    def test_visible_fields_checked_together(self):
        for clue in ("B20260923-017","A-039","MRG-CRATES-OTHER-0001",
                     self.c["fix_commits"][0][:10].upper(),self.c["family"],
                     "see https://github.com/example/project/pull/3","root cause"):
            with self.subTest(clue=clue), self.assertRaisesRegex(ValueError,"leakage"):
                self.validate(dict(self.r,goal=clue))
        with self.assertRaisesRegex(ValueError,"leakage"):
            self.validate(dict(self.r,visible_diagnostic=self.file("redacted",b"hidden_regressions")))

    def test_exception_needs_reviewable_behavior(self):
        for outcome in ("specified_panic","handled_panic","specified_abort"):
            r=copy.deepcopy(self.r)
            r["allowed_outcomes"]=[outcome]
            r["reference"]["observed"]=outcome
            for rule in ("","exit code = 101"):
                r["outcome_rules"][outcome]=rule
                with self.subTest(outcome=outcome,rule=rule), self.assertRaisesRegex(ValueError,"behavior rule"):
                    self.validate(r)
            r["outcome_rules"][outcome]="expected marker observed before termination"
            self.validate(r)

    def test_exit_alone_is_not_behavior(self):
        for key in ("legal_controls","hidden_regressions"):
            for text in ("0","returncode == 0","exit status: 0","退出码为0"):
                r=copy.deepcopy(self.r)
                r[key][0]["assertion"]=text
                with self.subTest(key=key,text=text), self.assertRaisesRegex(ValueError,"exit status"):
                    self.validate(r)


if __name__=="__main__":
    unittest.main()
