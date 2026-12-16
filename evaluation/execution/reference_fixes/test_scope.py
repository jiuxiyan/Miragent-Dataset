"""Verify the partitions, including failure cases for accidental promotion."""

import csv, io, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import status as s


class Scope(unittest.TestCase):
    def setUp(self):
        self.inputs = [s.source(k) for k in s.FROZEN]
        self.base, self.pairs, self.fixes = self.inputs

    def rejects(self):
        with self.assertRaises(ValueError):
            s.summarize(s.merge(*self.inputs))

    def test_accounting(self):
        rows = s.merge(*self.inputs)
        x = s.summarize(rows)
        self.assertEqual((x["total"], x["pending"], x["preferred"], x["maintenance"]), (120, 34, 73, 37))
        self.assertEqual(sum(t["compile_separate"] or t["extended_runtime"] for t in rows), 114)
        self.assertEqual(sum(t["formal_runtime"] and t["prior_review"] for t in rows), 3)
        self.assertEqual(
            sum(t["extended_runtime"] and not t["formal_runtime"] and bool(t["patch"]) for t in rows), 34
        )
        self.assertEqual(
            {t["a_id"] for t in rows if t["preferred"]},
            {i for i, v in self.pairs.items() if v["recommended"]},
        )

    def test_csv(self):
        p = s.products()
        data = list(csv.reader(io.StringIO(p["scope.zh.csv"].decode("utf-8-sig"))))
        self.assertEqual(len(data), 121)
        self.assertEqual(len(set(map(len, data))), 1)
        self.assertEqual(
            [sum(line[n] == "是" for line in data[1:]) for n in range(4, 10)], [76, 107, 110, 4, 6, 73]
        )
        self.assertEqual(len(set(line[0] for line in data[1:])), 120)
        self.assertFalse(any(v.startswith(("=", "+", "-", "@", "\t", "\r")) for row in data for v in row))

    def test_ordinary_is_separate(self):
        self.fixes["A-022"]["repair_target_runs"] = 1
        self.rejects()

    def test_ordinary_cannot_promote(self):
        self.pairs["A-001"]["admitted_historical"] = True
        self.rejects()

    def test_no_archival_as_primary_proof(self):
        self.pairs["A-016"]["original_ub_supported"] = True
        self.rejects()

    def test_pending_cannot_join_fr4(self):
        self.base["A-068"]["versions"].append("fr-4")
        self.rejects()

    def test_no_mixing_compile(self):
        self.base["A-119"]["versions"].append("fr-6")
        self.rejects()

    def test_no_excluding_review_silently(self):
        self.pairs["A-050"]["recommended"] = True
        self.rejects()

    def test_missing(self):
        self.base.pop("A-002")
        self.rejects()

    def test_identities(self):
        self.fixes["A-093"]["archive"] = self.fixes["A-008"]["archive"]
        self.rejects()

    def test_dual_conditions(self):
        self.pairs["A-104"]["paired_reference_pass"] = False
        self.rejects()

    def test_hold(self):
        self.fixes["A-093"]["extra"] = "matched"
        self.rejects()

    def test_contract(self):
        self.pairs["A-046"]["configuration_count"] += 1
        self.rejects()

    def test_unrun(self):
        self.base["A-050"]["method_result"] = 0
        self.rejects()


if __name__ == "__main__":
    unittest.main()
