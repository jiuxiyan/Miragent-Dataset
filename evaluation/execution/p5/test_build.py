"""P5 cross-checks in memory; no changes to the candidate directory."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build


class CandidateTests(unittest.TestCase):
    def reject(self,suffix,mutate):
        load=build.data
        def substituted(path):
            r=load(path)
            if str(path).endswith("/"+suffix):
                mutate(r)
            return r
        with patch.object(build,"data",side_effect=substituted):
            with self.assertRaises(ValueError):
                build.build()

    def test_gate_coverage(self):
        for gate in range(6):
            with self.subTest(gate=gate):
                row=dict(approved=True,validated=True,gates=["pass"]*6,reviewer="synthetic",
                         required_scenarios=["abstract-check"])
                row["gates"][gate]="unknown"
                with self.assertRaises(ValueError):
                    build.disposition({"demo"},{"demo":"admit"},{"demo":row})

    def test_false_draft_promotion(self):
        self.reject("adjudication/review.jsonl",lambda a:a[0].update(approved=True))

    def test_absent_record(self):
        self.reject("review-scan.json",lambda a:a["cases"].pop("A-062"))

    def test_regression_mismatch(self):
        self.reject("pilot/repeat.json",lambda a:a["normal_regression"][0].update(matched=False))

    def test_mutated_history(self):
        self.reject("execution/cases.csv",lambda a:a[0].update(准入决定="准入"))

    def test_missing_control(self):
        self.reject("controls/cases.csv",lambda a:a.pop())

    def test_changed_ownership(self):
        self.reject("lineage/assignments.csv",lambda a:next(r for r in a if r["a_id"]=="A-118").update(isolation_group="A-118"))

    def test_duplicate_scenario(self):
        self.reject("compile/scenarios.csv",lambda a:a[0].update(scenario_id=a[1]["scenario_id"]))

    def test_dropped_failure(self):
        self.reject("p4/controls/held.json",lambda a:a["individual_runs"][0].update(matched=True))

    def test_incomplete_scope(self):
        self.reject("p4/dispositions.csv",lambda a:a.pop())


if __name__=="__main__":
    unittest.main()
