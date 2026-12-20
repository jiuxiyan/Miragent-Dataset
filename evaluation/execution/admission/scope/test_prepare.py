from pathlib import Path
import unittest
from unittest.mock import patch
import prepare as p


class CheckDrafts(unittest.TestCase):
    def bad(self,filename,mutate):
        orig=p.keyed
        def altered(path,*a,**k):
            out=orig(path,*a,**k)
            if path.name==filename:mutate(out)
            return out
        with patch.object(p,"keyed",side_effect=altered),self.assertRaises(ValueError):p.generate()

    def test_worksheets(self):
        out=p.generate()
        self.assertEqual(len([k for k in out if k.suffix==".md"]),4)

    def test_missing(self):
        self.bad("P5-PILOT-SCOPE.csv",lambda r:r.pop("A-119-C01"))

    def test_case(self):
        self.bad("P5-PILOT-SCOPE.csv",lambda r:r["A-075-C01"].update(crate="unknown"))

    def test_signoff(self):
        self.bad("P5-PILOT-SCOPE.csv",lambda r:r["A-062-P1"].update(状态="批准"))

    def test_wrong_owner(self):
        self.bad("tasks.csv",lambda r:r["A-119"].update(isolation_group="A-075"))

    def test_omitted_target(self):
        self.bad("P5-PILOT-SCOPE.csv",lambda r:r["A-119-C01"].update(建议用途="辅助"))


if __name__=="__main__":
    unittest.main()
