"""Offline receipt integrity checks. These tests never invoke Cargo."""
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from reference_controls import RECEIPTS, guard, repin, sha, unpack, verify


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.items = [json.loads(s) for s in RECEIPTS.read_text(encoding="utf8").splitlines()]

    def reject(self):
        path = self.root / "invalid.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in self.items), encoding="utf8")
        with self.assertRaises(ValueError):
            verify(path)

    def test_snapshot(self):
        items = verify()
        self.assertEqual({x["a_id"] for x in items if x["status"] == "metadata_blocked"},
                         {"A-020", "A-068"})
        self.assertEqual({x["a_id"] for x in items if x["status"] == "compile_failed"},
                         {"A-005", "A-036"})
        self.assertEqual(sum(x["matched"] for x in items), 11)

    def test_skipped_does_not_mean_passed(self):
        self.items[0]["matched"] = True
        self.reject()

    def test_output_drift(self):
        self.items[1]["stdout"] = "ok\n"
        self.reject()

    def test_swapped_endpoint(self):
        self.items[0]["reference_sha256"] = self.items[1]["reference_sha256"]
        self.reject()

    def test_unexpected_run_after_failure(self):
        self.items[0]["exit_code"] = 0
        self.reject()

    def test_command_drift(self):
        self.items[1]["commands"][-1][-1] = "other"
        self.reject()

    def test_bad_lock(self):
        lock = '[[package]]\nname="test"\nversion="1"\n'
        with self.assertRaises(ValueError):
            repin(lock, dict(crate="test", version="1", reference_endpoint="2"))

    def test_no_extraction_outside_subject(self):
        archive = self.root / "test-1.crate"
        with tarfile.open(archive, "w:gz") as f:
            member = tarfile.TarInfo("test-1/../unexpected")
            member.size = 1
            f.addfile(member, io.BytesIO(b"x"))
        for digest in ("0" * 64, sha(archive.read_bytes())):
            with self.assertRaises(ValueError):
                unpack(archive, digest, self.root / "subject")
        self.assertFalse((self.root / "unexpected").exists())

    def test_extra_packages(self):
        with self.assertRaises(ValueError):
            guard({"packages": [{}, {}, {}]}, self.root, self.items[0])


if __name__ == "__main__":
    unittest.main()
