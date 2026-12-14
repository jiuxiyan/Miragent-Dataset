"""No Rust builds or project inputs. Check filters and internal cross-table counts."""
import json
import unittest
from collections import Counter
from audit import HERE, rows, clean_manifest, source_proof, sha


class TestAudit(unittest.TestCase):
    def test_configuration_isolation(self):
        for item in ({"dependencies":{"k":{"path":"../etc"}}},
                     {"build-dependencies":{"k":{"git":"remote"}}},
                     {"target":{"x":{"dependencies":{"k":{"workspace":True}}}}},
                     {"bin":[{"path":"../x"}]}, {"patch":{}}, {"replace":{}},
                     {"package":{"build":"/outside"}}):
            self.assertFalse(clean_manifest({"package":{},**item}))

    def test_hint_is_not_proof(self):
        p={"layout":"direct","instances":[{"artifact_id":"item","root":"batch/case"}]}
        m={("item","batch/pkg/Cargo.toml"):sha(b"one")}
        self.assertEqual(source_proof(p,m,"k","../pkg",b"one"),"path_equal")
        self.assertEqual(source_proof(p,m,"k","../pkg",b"two"),"path_changed")
        self.assertEqual(source_proof(p,m,"k","/external/pkg",b"one"),"suffix_equal")
        p["instances"][0]["artifact_id"]="different"
        self.assertEqual(source_proof(p,m,"k","../pkg",b"one"),"not_located")

    def test_snapshot(self):
        report=json.loads((HERE/"summary.json").read_text())
        cases=rows(HERE/"cases.csv")
        views=rows(HERE/"views.csv")
        deps=rows(HERE/"dependencies.csv")
        self.assertEqual((len(cases),len(views),len(deps)),(37,89,299))
        self.assertEqual(Counter(x["metadata"] for x in views),report["results"])
        self.assertEqual(Counter(x["origin"] for x in deps),report["registry_archives"])
        self.assertEqual(len({x["sha256"] for x in deps}),len(deps))
        self.assertEqual([x["a_id"] for x in cases if x["paired_metadata"]=="1"],report["paired_cases"])
        for x in views:
            ds=[d for d in deps if x["view_sha256"][:12] in d["view_prefixes"].split("|")]
            self.assertEqual(len(ds),int(x["registry_pins"]))
            self.assertEqual(sum(d["origin"]=="missing" for d in ds),int(x["missing"]))
            if x["metadata"]=="metadata_matched":
                self.assertEqual((x["linked"],x["missing"],x["layout"]),("1","0","direct"))
                self.assertIn(x["binding"],("old","reference"))


if __name__=="__main__":
    unittest.main()
