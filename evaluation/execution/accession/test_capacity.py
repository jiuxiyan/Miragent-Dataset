"""Set arithmetic and blank worksheets. These checks cannot create an authenticated record."""
import unittest
from capacity import ceiling,LOST,BY_GROUP,scenarios,role_table,wl,PLAN
class Capacity(unittest.TestCase):
    def test_current_ceiling(self):
        self.assertEqual(ceiling(LOST,set(),set()),114)
        self.assertEqual(ceiling(set(),set(),set()),120)
    def test_exclusions_do_not_double_count(self):
        self.assertEqual(ceiling(LOST,{'A-039'},{'A-041'}),114)
        self.assertEqual(ceiling(LOST,set(),{'A-041','A-078'}),113)
    def test_group_removes_all_members_once(self):
        self.assertEqual(ceiling(LOST,{'A-061'},{'A-078'}),111)
    def test_bad_member_or_group(self):
        for args in [({'fake'},set(),set()),(set(),{'fake'},set()),(set(),set(),{'fake'})]:
            with self.assertRaises(ValueError):ceiling(*args)
    def test_all_eligibility_cases(self):
        x=scenarios()
        self.assertEqual(len(x),42)
        self.assertEqual(sum(r['对应编号组合数']for r in x),2048)
        self.assertEqual([v['条件上限']for v in x[:6]],[114,113,112,111,110,109])
    def test_hidden_group_intersection(self):
        cases=wl.worksheet_rows([wl.details(i)for i in PLAN])
        self.assertFalse(any(r[k]for k in wl.USAGE_FIELDS for r in cases['usage.csv']))
        self.assertEqual({r['原编号'] for r in cases['first-usage.csv']if r['隔离组']=='A-061'},BY_GROUP['A-061'])
    def test_worksheet_text(self):
        for value in (' +1','-3','@tag','=f()'):
            with self.assertRaises(ValueError):wl.clean_table([{'demo':value}])
    def test_coverage_by_role(self):
        for r in role_table():
            self.assertEqual(len(set(r['原编号按当前优先顺序'].split())),r['原编号数'])
if __name__=='__main__':unittest.main()
