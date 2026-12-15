from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit


class Integrity(unittest.TestCase):
    def test_saved(self):
        audit.compare(audit.audit())

    def test_count_by_layer(self):
        rows=audit.load(audit.HERE/"matrix.csv")
        n=audit.Counter()
        for r in rows:
            n[r["layer"]]+=int(r["observations"])
        self.assertEqual(n,{"historical":90,"alternative":3,"auxiliary":12,"baseline":4,"pilot":28})
        self.assertEqual(sum(int(r["observations"]) for r in rows if r["relation"] in {"target","compile_target"}),50)
        self.assertTrue(all(r["admitted"]=="no" for r in rows))

    def test_inconsistent_environment(self):
        source=audit.load
        def read(p):
            result=source(p)
            if p.name=="history.json":result["cases"][0]["environment_as_recorded"]["host"]=audit.MAC
            return result
        with patch.object(audit,"load",side_effect=read):
            with self.assertRaises(ValueError):audit.audit()

    def test_unsigned(self):
        source=audit.load
        def read(p):
            result=source(p)
            if p.name=="review-ledger.json":result["unsigned"]=["A-119"]
            return result
        with patch.object(audit,"load",side_effect=read):
            with self.assertRaises(ValueError):audit.audit()

    def test_baseline_feature_drift(self):
        source=audit.keyed
        def read(p,*args,**kw):
            result=source(p,*args,**kw)
            if isinstance(p,Path) and p.name=="scenarios.csv" and p.parent.name=="compile":
                result["A-119-C01"]["enabled_feature_count"]="1"
            return result
        with patch.object(audit,"keyed",side_effect=read):
            with self.assertRaises(ValueError):audit.audit()


if __name__=="__main__":
    unittest.main()
