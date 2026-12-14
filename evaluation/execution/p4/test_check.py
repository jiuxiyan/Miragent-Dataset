"""In-memory consistency checks. No fixtures or evidence are modified."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check


class Tests(unittest.TestCase):
    def test_deduplicate(self):
        rows, groups, s = check.build()
        self.assertEqual((len(rows), len(groups)), (120, 110))
        self.assertEqual(s["first_stage"], {"P1":2,"P3":17,"P4":101})
        self.assertEqual(s["public_legal"]["with_any_pair"], 17)
        self.assertEqual(s["public_legal"]["new_profile_pairs"], 15)
        self.assertEqual(len(s["cross_batch_groups"]), 4)
        self.assertIsNone(s["task_units"]["total_independent_tasks"])

    def reject(self, path, edit):
        read = check.read
        def altered(p):
            value = read(p)
            if p == path:
                edit(value)
            return value
        with patch.object(check, "read", side_effect=altered):
            with self.assertRaises(ValueError):
                check.build()

    def test_missing_material_row(self):
        self.reject(check.P / "materials/cases.csv", lambda rows: rows.pop())

    def test_split_related_sources(self):
        data = check.index(check.DATA / "cases.jsonl")
        data["A-114"]["split_group"] = "A-114"
        with self.assertRaises(ValueError):
            check.memberships(data)

    def test_false_approval(self):
        self.reject(check.EX / "cases.csv", lambda rows: rows[0].update(准入决定="准入"))

    def test_duplicate_side(self):
        self.reject(check.EX / "p1/public.json", lambda rows: rows.append(rows[0]))

    def test_wrong_archive(self):
        self.reject(check.P / "controls/receipts.json", lambda r: r["rows"][0].update(archive_sha256="0"*64))

    def test_disagreement_cannot_pass(self):
        self.reject(check.P / "controls/held.json", lambda r: r["individual_runs"][0].update(matched=True))

    def test_mixed_configuration(self):
        def change(rows):
            row = next(r for r in rows if r["profile"]=="release")
            row["profile"]="dev"
        self.reject(check.EX / "p3/controls/receipts.jsonl", change)

    def test_failed_phase(self):
        self.reject(check.EX / "p3/controls/receipts.jsonl", lambda r: r[0]["phases"][-1].update(exit_code=1))


if __name__ == "__main__":
    unittest.main()
