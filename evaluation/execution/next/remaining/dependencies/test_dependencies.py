"""Synthetic edge cases and read-only checks on the P5.4 summaries."""
import importlib.util
from pathlib import Path
import unittest

P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("registry_scope",P/"audit.py")
a=importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class Checks(unittest.TestCase):
    def test_features(self):
        cfg={"features":{"default":["std"],"std":["foo?/std"],"extra":["dep:foo"]}}
        view={"default_features":"1","features":""}
        self.assertNotIn("foo",a.enabled_root(cfg,view))
        view["features"]="extra"
        self.assertIn("foo",a.enabled_root(cfg,view))
        cfg["features"]["std"]=["foo/std"]
        view["features"]=""
        self.assertIn("foo",a.enabled_root(cfg,view))

    def test_target_conditions(self):
        cfg={'target_arch="aarch64"','target_os="macos"',"unix"}
        self.assertIs(a.target_select('cfg(any())',cfg),False)
        self.assertIs(a.target_select('cfg(all(unix, not(windows), target_os = "macos"))',cfg),True)
        self.assertIs(a.target_select('cfg(any(target_arch="wasm32", windows))',cfg),False)
        self.assertIsNone(a.target_select("cfg(other_flag)",cfg))
        self.assertIs(a.target_select("cfg(all(other_flag, windows))",cfg),False)

    def test_exact_versions(self):
        subject={"name":"subject","dependencies":["same 1.0.0","same 2.0.0"]}
        args=dict(subject=b'[dependencies]\nsame="*"\n',pkgs=[dict(name="same",source=a.p4.REGISTRY,
                  version=v,checksum=h) for v,h in [("1.0.0","x"),("2.0.0","y")]],root=subject,
                  v={"default_features":"1","features":""},holes={"x","y"})
        paths=a.paths(args,{"x":None,"y":None},set())
        self.assertEqual(paths["x"]["normal"][-1],"same@1.0.0")
        subject["dependencies"]=["same"]
        with self.assertRaises(ValueError):
            a.paths(args,{"x":None,"y":None},set())

    def test_paths_and_priority(self):
        pins=a.p4.rows(P/"supplement.csv")
        paths=a.p4.rows(P/"paths.csv")
        self.assertEqual(len(pins),len({r["sha256"] for r in pins}))
        self.assertEqual({r["sha256"] for r in paths},{r["sha256"] for r in pins})
        self.assertEqual([r["crate"] for r in pins if "|" in r["cases"]],["rand_pcg"])
        for r in pins:
            rows=[k for k in paths if k["sha256"]==r["sha256"]]
            self.assertEqual(int(r["views"]),len(rows))
            self.assertEqual(r["route"],min([v["route"] for v in rows],key=a.PRIORITY.index))

    def test_graph_receipts(self):
        rows=a.p4.rows(P/"views.csv")
        matched=[r for r in rows if r["result"]=="filtered_metadata_matched"]
        self.assertEqual({r["a_id"] for r in matched},{"A-067"})
        self.assertEqual({r["binding"] for r in matched},{"old","reference"})
        self.assertEqual(len({r["active_pins_digest"] for r in matched}),1)
        self.assertEqual(len({r["lock_sha256"] for r in matched}),2)
        self.assertTrue(all(r["metadata_code"]==r["tree_code"]=="0" and
                        r["lock_unchanged"]=="yes" for r in matched))
        self.assertTrue(all(not r["metadata_code"] for r in rows if r["result"].startswith("not_run")))


if __name__=="__main__":
    unittest.main()
