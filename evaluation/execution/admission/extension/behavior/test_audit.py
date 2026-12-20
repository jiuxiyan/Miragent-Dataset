"""In-memory checks over redacted metadata only."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.h=a.rows(a.HERE/"history.csv")

    def test_consistency(self):
        for name,raw in a.build().items():
            self.assertEqual((a.HERE/name).read_bytes(),raw)
        self.assertEqual(sum(int(x["new_target_scenarios"]) for x in a.cases(self.h)),6)

    def test_missing_scenario(self):
        with self.assertRaises(ValueError):a.scene_rows(self.h[:-1])

    def test_duplicate_scenario(self):
        self.h[4]["scenario_id"]=self.h[3]["scenario_id"]
        with self.assertRaises(ValueError):a.scene_rows(self.h)

    def test_duplicate_existing_case(self):
        original=a.rows
        def altered(path):
            res=original(path)
            if path==a.B/"scenarios.csv":
                res.append(dict(a_id="A-019",scenario_id="A-019-OTHER",role="target"))
            return res
        with patch.object(a,"rows",side_effect=altered):
            with self.assertRaises(ValueError):a.scene_rows(self.h)

    def test_compile_is_not_runtime(self):
        self.h[2]["reference_runtime_executions"]="1"
        with self.assertRaises(ValueError):a.scene_rows(self.h)

    def test_reused_log_retained(self):
        self.h[3]["old_missing_process_metadata"]="0"
        with self.assertRaises(ValueError):a.historical_format(self.h)

    def test_not_fresh(self):
        self.h[0]["origin"]="new"
        with self.assertRaises(ValueError):a.scene_rows(self.h)

    def test_do_not_relabel_disagreement(self):
        original=a.load
        def altered(path):
            values=original(path)
            if path.name=="observation.json":values["confirmed_cause"]="invented"
            return values
        with patch.object(a,"load",side_effect=altered):
            with self.assertRaises(ValueError):a.disagreement()


if __name__=="__main__":
    unittest.main()
