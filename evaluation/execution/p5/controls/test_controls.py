"""Mutation checks on synthetic receipts. No external execution."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


class RecordedControls(unittest.TestCase):
    def test_snapshot(self):
        cases = audit.reconcile()
        self.assertEqual(17, len(cases))
        self.assertEqual(26, sum(c["matched_pairs"] for c in cases))
        self.assertEqual(audit.Counter(r["evidence"] for r in cases), {
            "public_assertions": 12, "baseline_assertions": 2,
            "adapted_assertions": 2, "stdout_only": 1,
        })

    def test_missing_duplicate_or_cross_profile(self):
        old = ("X", "P3", "dev", "old", "client", "out")
        ref = ("X", "P3", "dev", "reference", "client", "out")
        self.assertEqual(len(audit.check_pairs([old, ref])), 1)
        for rows in ([old], [old, old, ref], [old, ref[:2]+("release",)+ref[3:]],
                     [old, ref[:4]+("other", "out")], [old, ref[:5]+("other",)]):
            with self.assertRaises(ValueError):
                audit.check_pairs(rows)

    def test_exit_and_assertion(self):
        r = dict(metadata_exit_code=0, check_exit_code=0, exit_code=0, matched=True,
                 expected_stdout="ok", baseline_stdout="ok\n", stdout="ok\n")
        self.assertEqual(audit.baseline_state(r), "matched")
        for change in (dict(exit_code=False), dict(exit_code=None), dict(stdout=""),
                       dict(metadata_exit_code=101), dict(check_exit_code=101)):
            with self.assertRaises(ValueError):
                audit.baseline_state(dict(r, **change))

    def test_blocked_is_not_a_runtime_failure(self):
        r = dict(metadata_exit_code=101, check_exit_code=None, exit_code=None, matched=False, stdout=None)
        self.assertEqual(audit.baseline_state(r), "metadata_blocked")
        self.assertEqual(audit.baseline_state(dict(r, metadata_exit_code=0, check_exit_code=101)),
                         "compile_failed")
        with self.assertRaises(ValueError):
            audit.baseline_state(dict(r, exit_code=0))

    def test_adapter_mismatch(self):
        row = next(r for r in audit.read(audit.P3/"receipts.jsonl")
                   if r["a_id"] == "A-005" and r["side"] == "reference")
        stage_names = ("metadata", "compile", "control")
        with self.assertRaises(ValueError):
            audit.check_phases(dict(row, client_feature=None), stage_names, "phase", row["expected_stdout"])


if __name__ == "__main__":
    unittest.main()
