"""Regression tests, using temporary directories and mock receipts only."""
import copy
import tempfile
import unittest
from pathlib import Path
from review import artifact, blank, validate
from stage import rows, sha, stage, sums, tomllib


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases={r["a_id"]:r for r in rows("cases.jsonl")}
        cls.projects=rows("projects.jsonl")
        cls.index=sums()

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp=Path(tmp.name)

    def prepare(self,cid):
        stage(self.cases[cid],[p for p in self.projects if p["a_id"]==cid],self.tmp/cid,self.index)
        return self.tmp/cid

    def test_reject_unavailable(self):
        for cid in ["A-002","A-010","A-013","A-113"]:
            with self.assertRaises(ValueError):
                self.prepare(cid)
            self.assertFalse((self.tmp/cid).exists())

    def test_no_overwrite(self):
        self.prepare("A-005")
        with self.assertRaises(ValueError):
            self.prepare("A-005")

    def test_preserve_different_features(self):
        root=self.prepare("A-042")
        features=[]
        for name in ["project-01","project-02"]:
            path=root/"checks"/name
            dep=tomllib.loads((path/"Cargo.toml").read_text())["dependencies"]["lz4_flex"]
            self.assertEqual((path/dep["path"]).resolve(),(root/"subject").resolve())
            features.append(dep["features"])
        self.assertIn("safe-decode",features[0])
        self.assertNotIn("safe-decode",features[1])

    def test_registry_and_lock(self):
        for cid in ["A-011","A-022","A-059","A-073","A-117"]:
            root=self.prepare(cid)
            for project in (root/"checks").iterdir():
                cfg=tomllib.loads((project/"Cargo.toml").read_text())
                pkgs=tomllib.loads((project/"Cargo.lock").read_text())["package"]
                local={p["name"] for p in pkgs if "source" not in p}
                self.assertEqual(local,{self.cases[cid]["crate"],cfg["package"]["name"]})
                self.assertFalse((project/"miri-target").exists())

    def test_rollback_on_bad_hash(self):
        idx=dict(self.index)
        idx["cases/A-005/harness-original/project-01/Cargo.toml"]="0"*64
        with self.assertRaises(ValueError):
            stage(self.cases["A-005"],[p for p in self.projects if p["a_id"]=="A-005"],self.tmp/"demo",idx)
        self.assertEqual(list(self.tmp.iterdir()),[])

    def receipt(self,text):
        data=("unit test only "+text).encode()
        (self.tmp/text).write_bytes(data)
        return {"file":text,"sha256":sha(data)}

    def record(self,c):
        x=blank(c)
        x.update(provenance="original",goal="mock",editable_paths=["src/lib.rs"],api_policy="preserve",
            environment=dict(toolchain="mock",target="mock",profile="dev",flags=[],seeds=[],features=[],repetitions=1),
            witness=self.receipt("input"),original_report=self.receipt("before"),
            visible_diagnostic=self.receipt("visible"),allowed_outcomes=["normal"],
            legal_controls=[dict(assertion="fixture",passed=True,receipt=self.receipt("control"))],
            hidden_regressions=[dict(assertion="fixture",passed=True,receipt=self.receipt("hidden"))],
            review=dict(reviewer="unit test",approved=True,inputs_redacted=True))
        x["baseline"].update(observed="target_ub",target_confirmed=True,bound_source_sha256=c["source_sha256"])
        x["reference"].update(observed="normal",receipt=self.receipt("reference"))
        return x

    def test_review_gate(self):
        c=self.cases["A-005"]
        r=self.record(c)
        validate(c,r,self.tmp)
        for key,val in [("legal_controls",[]),("hidden_regressions",[]),("source_sha256","bad"),
                        ("api_policy",None),("visible_diagnostic",self.receipt("A-005")),
                        ("editable_paths",["../test"]),("allowed_outcomes",["any_error"])]:
            invalid=copy.deepcopy(r)
            invalid[key]=val
            with self.assertRaises(ValueError):
                validate(c,invalid,self.tmp)
        (self.tmp/"before").write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            validate(c,r,self.tmp)

    def test_compile_track(self):
        c=self.cases["A-075"]
        r=self.record(c)
        with self.assertRaises(ValueError):
            validate(c,r,self.tmp)
        r["baseline"]["observed"]="compile_accepted"
        r["allowed_outcomes"]=["expected_compile_rejection"]
        r["reference"]["observed"]="expected_compile_rejection"
        with self.assertRaises(ValueError):
            validate(c,r,self.tmp)
        r["rejection_rule"]="specified compiler diagnostic in a mock example"
        validate(c,r,self.tmp)

    def test_path_escape(self):
        with self.assertRaises(ValueError):
            artifact(self.tmp,{"file":"../outside","sha256":"0"*64})


if __name__=="__main__":
    unittest.main()
