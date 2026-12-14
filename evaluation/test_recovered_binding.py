"""Synthetic manifest and lock checks with one pinned release. No Rust invocation."""
import tempfile
import unittest
from pathlib import Path

from recovered_binding import bind
from stage import BIND, rows, sha, sums, tomllib


class BindingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = next(c for c in rows("cases.jsonl") if c["a_id"] == "A-003")
        cls.index = sums()
        cls.manifest = ('[package]\nname="fixture"\nversion="0.1.0"\n[dependencies]\n'
                        'ash={path="/historical/path",default-features=false}\n')
        cls.lock = ('version=3\n[[package]]\nname="fixture"\nversion="0.1.0"\n'
                    'dependencies=["ash"]\n[[package]]\nname="ash"\n'
                    'version="' + cls.case["version"] + '"\n')

    def fixture(self, manifest=None, lock=None):
        m = (manifest or self.manifest).encode()
        l = (lock or self.lock).encode()
        v = dict(a_id="A-003", binding="old", layout="direct", lock_state="linked",
                 view_sha256=sha(m + l), manifest_sha256=sha(m), lock_sha256=sha(l))
        return v, {sha(m): m, sha(l): l}

    def test_metadata_only(self):
        v, raw = self.fixture()
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp).resolve() / "A-003"
            result = bind(self.case, v, raw, dest, self.index)
            self.assertEqual(result["state"], "metadata_bound")
            self.assertEqual(bind(self.case, v, raw, index=self.index), result)
            md = dest / "metadata" / v["view_sha256"]
            self.assertEqual({p.name for p in md.iterdir()}, {"Cargo.toml", "Cargo.lock"})
            after = (md / "Cargo.toml").read_bytes()
            self.assertEqual(result["manifest_sha256"], sha(after))
            self.assertEqual(after.decode(), self.manifest.replace("/historical/path", BIND))
            self.assertEqual((md / "Cargo.lock").read_text(), self.lock)
            dep = tomllib.loads(after.decode())["dependencies"]["ash"]
            self.assertEqual((md / dep["path"]).resolve(), dest / "subject")
            self.assertFalse((dest / "subject/Cargo.toml").stat().st_mode & 0o222)

    def test_external_dependency(self):
        view, raw = self.fixture(self.manifest + 'other={path="../elsewhere"}\n')
        self.assertEqual(bind(self.case, view, raw)["state"], "external_paths")

    def test_missing_feature(self):
        view, raw = self.fixture(self.manifest.replace("false}", 'false, features=["_missing_"]}'))
        self.assertEqual(bind(self.case, view, raw)["state"], "feature_review")

    def test_non_old_or_inline(self):
        view, raw = self.fixture()
        for change in (dict(layout="inline"), dict(binding="reference"), dict(lock_state="missing")):
            self.assertEqual(bind(self.case, dict(view, **change), raw)["state"], "not_applicable")

    def test_edited_lock_or_wrong_version(self):
        v, raw = self.fixture()
        raw[v["lock_sha256"]] += b" "
        with self.assertRaises(ValueError):
            bind(self.case, v, raw)
        v, raw = self.fixture(lock=self.lock.replace(self.case["version"], "999.0.0"))
        with self.assertRaises(ValueError):
            bind(self.case, v, raw)

    def test_cross_case_and_escape(self):
        v, raw = self.fixture()
        with self.assertRaises(ValueError):
            bind(self.case, dict(v, a_id="A-005"), raw)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve() / "A-003"
            with self.assertRaises(ValueError):
                bind(self.case, dict(v, view_sha256="../outside"), raw, base, self.index)
            self.assertFalse(base.exists())


if __name__ == "__main__":
    unittest.main()
