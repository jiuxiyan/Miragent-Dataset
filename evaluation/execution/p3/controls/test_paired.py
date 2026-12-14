"""Check saved positive observations. No Rust commands."""
import json
import tempfile
import unittest
from pathlib import Path

from paired import SAVED, verify


class TestPaired(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "trial.jsonl"
        self.rows = [json.loads(s) for s in SAVED.read_text().splitlines()]
        self.stderr = json.loads(SAVED.with_suffix(".stderr.json").read_text())

    def reject(self):
        self.path.write_text("".join(json.dumps(r) + "\n" for r in self.rows))
        self.path.with_suffix(".stderr.json").write_text(json.dumps(self.stderr))
        with self.assertRaises(ValueError):
            verify(self.path)

    def row(self, cid, side="reference"):
        return next(r for r in self.rows if (r["a_id"], r["side"]) == (cid, side))

    def test_pairs(self):
        records = verify()
        self.assertEqual(len({r["a_id"] for r in records}), 10)
        self.assertEqual(sum(r["status"] == "matched" for r in records), 22)
        pairs = {}
        for r in records:
            key = (r["a_id"], r["profile"])
            pairs.setdefault(key, {})[r["side"]] = r["phases"][-1]["stdout"]
        self.assertEqual(len(pairs), 11)
        for obs in pairs.values():
            self.assertEqual(obs["old"], obs["reference"])

    def test_output(self):
        self.row("A-118")["phases"][-1]["stdout"] = "ok\n"
        self.reject()

    def test_features(self):
        self.row("A-020")["active"]["rgb"]["features"] = []
        self.reject()

    def test_dependency(self):
        self.row("A-020")["active"]["bytemuck"]["version"] = "1.25.0"
        self.reject()

    def test_profile(self):
        self.row("A-117")["profile"] = "release"
        self.reject()

    def test_unexpected_program(self):
        self.row("A-019")["phases"][-1]["command"][-3] = "another"
        self.reject()

    def test_warnings(self):
        self.stderr[next(iter(self.stderr))] = "changed"
        self.reject()

    def test_identity(self):
        self.row("A-065")["archive_sha256"] = self.row("A-065", "old")["archive_sha256"]
        self.reject()

    def test_failed_metadata(self):
        self.row("A-068")["phases"][0]["exit_code"] = 101
        self.reject()


if __name__ == "__main__":
    unittest.main()
