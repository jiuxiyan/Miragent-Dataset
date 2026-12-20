"""Keep record pairing strict, including error, precision and duplicate evidence cases."""
import unittest
from historic_roles import DIMS,eligible_unique,projection_match

class ArchiveRoles(unittest.TestCase):
    def setUp(self):
        self.a={k:0 for k in DIMS}
        self.a.update(cve_id='DEMO1',structural_score=0.714,composite_score=0.5,fix_succeeded=False)
    def test_numeric_summary(self):
        self.assertEqual(projection_match(self.a,dict(self.a,structural_score=0.7141)),['structural_score'])
    def test_rounding_is_not_arbitrary_tolerance(self):
        with self.assertRaises(ValueError):projection_match(self.a,dict(self.a,structural_score=0.7147))
    def test_boolean_is_not_int(self):
        with self.assertRaises(ValueError):projection_match(self.a,dict(self.a,fix_succeeded=0))
    def test_missing_column(self):
        b=self.a.copy()
        b.pop('judge_score')
        with self.assertRaises(ValueError):projection_match(self.a,b)
    def test_wrong_member(self):
        with self.assertRaises(ValueError):projection_match(self.a,dict(self.a,cve_id='DEMO2'))
    def test_alias_collision(self):
        self.assertFalse(eligible_unique(['DEMO1'],{'DEMO1'}))
        self.assertFalse(eligible_unique(['DEMO1','DEMO1'],set()))

if __name__=='__main__':unittest.main()
