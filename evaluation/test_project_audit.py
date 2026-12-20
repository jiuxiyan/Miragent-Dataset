"""Synthetic Cargo declarations. No Rust code, project execution or disk input."""
import unittest

from project_audit import inspect_project

CASE = dict(crate="widget", version="0.9.0", reference_endpoint="0.9.3", source_sha256="a" * 64)
BASE = '[package]\nname="probe"\nversion="0.1.0"\n'
DIRECT = BASE + '[dependencies]\nalias={ package="widget", path="../widget-0.9.0" }\n'
LOCK = '''version=3
[[package]]
name="probe"
version="0.1.0"
dependencies=["widget"]
[[package]]
name="widget"
version="0.9.0"
'''


def check(manifest=DIRECT, lock=None, root="example"):
    return inspect_project(CASE, manifest.encode(), None if lock is None else lock.encode(), root)


class Attribution(unittest.TestCase):
    def test_only_direct_edge(self):
        self.assertEqual(check(lock=LOCK)["binding"], "old")
        self.assertEqual(check(lock=LOCK.replace('["widget"]', '["bridge"]'))["binding"], "unresolved")
        self.assertEqual(check(BASE, LOCK)["binding"], "no_target")
        self.assertEqual(check(DIRECT.replace('package="widget"', 'package="other"'))["binding"],
                         "no_target")

    def test_lock_disambiguation(self):
        lock = LOCK + '[[package]]\nname="widget"\nversion="0.9.3"\n'
        self.assertEqual(check(lock=lock)["binding"], "ambiguous")
        self.assertEqual(check(lock=lock.replace('["widget"]', '["widget 0.9.0"]'))["binding"], "old")
        self.assertEqual(check(lock=lock.replace('["widget"]', '["widget 0.9.3"]'))["binding"],
                         "ambiguous")

    def test_path_hint(self):
        self.assertEqual(check()["binding"], "old_hint")
        self.assertEqual(check(DIRECT.replace("0.9.0", "0.9.3"))["binding"], "reference_hint")
        self.assertEqual(check(DIRECT.replace("0.9.0", "0.9.0-rootfix"), LOCK)["binding"], "variant")
        self.assertNotIn("private", str(check(DIRECT.replace("..", "/private"))))

    def test_inline(self):
        manifest = BASE.replace("probe", "widget").replace("0.1.0", "0.9.3")
        self.assertEqual(check(manifest)["binding"], "reference")
        self.assertEqual(check(manifest)["layout"], "inline")
        self.assertEqual(check(manifest, root="archive/minimum_fix")["binding"], "variant")
        self.assertEqual(check(manifest.replace("0.9.3", "0.8.1"))["binding"], "other_version")

    def test_pin_and_condition(self):
        dep = BASE + '[target.example.dev-dependencies]\nwidget="0.9.0"'
        self.assertEqual(check(dep)["binding"], "unresolved")
        self.assertEqual(check(dep.replace('"0.9.0"', '"=0.9.0"'))["binding"], "old")
        extra = DIRECT + '[dev-dependencies]\nwidget="=0.9.0"'
        self.assertEqual(check(extra)["binding"], "ambiguous")
        self.assertEqual(check(BASE + '[dependencies]\nwidget.workspace=true')["binding"], "unresolved")

    def test_source_conflicts(self):
        registry = LOCK + 'source="registry+https://example.invalid"\nchecksum="' + 'a'*64 + '"'
        self.assertEqual(check(lock=registry)["binding"], "ambiguous")
        dep = BASE + '[dependencies]\nwidget="=0.9.0"'
        self.assertEqual(check(dep, registry)["binding"], "old")
        self.assertEqual(check(dep, registry.replace("a"*64, "b"*64))["binding"], "ambiguous")
        self.assertEqual(check(dep, registry.replace("0.9.0", "0.9.3"))["binding"], "ambiguous")

    def test_invalid(self):
        self.assertEqual(check("bad toml")["binding"], "invalid")
        self.assertEqual(check(lock="bad toml")["lock_state"], "invalid")
        self.assertEqual(inspect_project(CASE, b"\xff", None, "old")["binding"], "invalid")


if __name__ == "__main__":
    unittest.main()
