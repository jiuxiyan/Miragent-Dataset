"""Fail-closed checks on synthetic statuses and copies of receipt metadata."""
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


class TestHistory(unittest.TestCase):
    def test_unattributed_outcome(self):
        for text, rc in [("", "rc=0"), ("Running executable", "rc=0"),
                         ("error: build failed", "rc=0"), ("error: build failed", "rc=1"),
                         ("error: Undefined Behavior: mock", "rc=1"),
                         ("error[E0277]: unrelated diagnostic", "rc=1"),
                         ("panicked at", "rc=1"), ("timed out", "rc=1")]:
            with self.assertRaises(ValueError):
                audit.outcome(text, rc, "sample-1.0", "dummy")

    def test_snapshot(self):
        raw = (audit.HERE / "history.json").read_text()
        cases = json.loads(raw)["cases"]
        self.assertEqual(sum(r["log_status_pairs"] for r in cases), 72)
        self.assertEqual(sum(r["primary_cells"] for r in cases), 28)
        self.assertEqual(sum(r["duplicate_logs_excluded"] for r in cases), 12)
        for term in ("src/", "MRG-", "ART-", ".rs", "B2026", "cargo-miri", "CVE-",
                     "/Users/", "/home/", "RUSTSEC-", "expected_stdout", "github.com"):
            self.assertNotIn(term, raw)

    def test_mismatched_metadata(self):
        aid = "A-062"
        store = audit.REPO.parent / "Miragent-A120-private"
        materials = audit.REPO / "Miragent-Recovered-All-Materials"
        if not (store.is_dir() and materials.is_dir()):
            self.skipTest("requires local recovery inputs")
        idx = json.loads((store / "cases" / aid / "index.json").read_bytes())
        with audit.read_evidence(materials, aid) as z:
            hist, go = audit.receipts(z, idx)
            ep = audit.identity(aid, idx, hist, go)
            files = {m["member"]: m for m in idx["members"] if m["artifact_id"] == audit.PINS[aid][0]}
            located = audit.projects(z, ep, files)
            key = next(x for x in files if x.endswith(".log"))
            incomplete = {k: v for k, v in files.items() if k != key}
            with self.assertRaises(ValueError):
                audit.matrix(z, ep, incomplete, located, go, hist)
            for change in (dict(case_id="wrong"), dict(fixed_version="other")):
                with self.assertRaises(ValueError):
                    audit.identity(aid, idx, dict(hist, **change), go)
            env = dict(hist["build_environment"], cargo_offline=False)
            with self.assertRaises(ValueError):
                audit.environment(dict(hist, build_environment=env), go)
            broken = {k: dict(v, sha256="0" * 64) if k.endswith(".rs") and "-old/" in k else v
                      for k, v in files.items()}
            with self.assertRaises(ValueError):
                audit.projects(z, ep, broken)


if __name__ == "__main__":
    unittest.main()
