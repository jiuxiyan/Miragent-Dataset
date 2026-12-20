"""Exercise pilot checks using only in-memory copies of sanitized observations."""
from pathlib import Path
import sys
import json
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import REPORT, HISTORY, P5, inventory, rows, sha, packed, check_runs, scenarios
from normal import project


class RuntimeTest(unittest.TestCase):
    def reject(self,modify):
        r=json.loads(REPORT.read_bytes())
        modify(r)
        for x in r['rows']:
            x['record_sha256']=sha(packed({k:v for k,v in x.items() if k!='record_sha256'}))
        with self.assertRaises(ValueError):
            check_runs(r,inventory())

    def test_scope(self):
        controls=scenarios(json.loads(HISTORY.read_bytes()),rows(P5/'scenarios.csv'))
        need={x['scenario_id'] for x in controls if x['proposed_scope']=='required_proposal'}
        self.assertEqual(need,{f'A-{cid}-H-target-0{n}' for cid in ['062','074'] for n in (1,2)})
        self.assertEqual({x['scenario_id'] for x in controls if x['proposed_scope']=='disputed'},
                         {'A-074-H-supplemental-01','A-074-H-supplemental-03'})
        self.assertEqual({x['scoring'] for x in controls},{'no'})

    def test_swapped_roles(self):
        h=json.loads(HISTORY.read_bytes())
        h['cases'][0]['paired_scenarios'][0]['role']='legal_control'
        with self.assertRaises(ValueError):
            scenarios(h,rows(P5/'scenarios.csv'))

    def test_missing_profile(self):
        self.reject(lambda r:r['rows'].pop())

    def test_weak_output(self):
        self.reject(lambda r:r['rows'][0]['stages'][-1].update(output_matched=False))

    def test_wrong_profile(self):
        self.reject(lambda r:r['rows'][0].update(profile='release'))

    def test_wrong_tree(self):
        self.reject(lambda r:r['rows'][0].update(subject_tree_sha256='0'*64))

    def test_failed_check(self):
        self.reject(lambda r:r['rows'][1]['stages'][1].update(code=1))

    def test_license(self):
        b=b'// License declaration\n'
        with self.assertRaises(ValueError):
            project(b,dict(a_id='A-074',file_id='F01',sha256=sha(b),release='held_for_review',license_links='0'))

    def test_visible_leak(self):
        b=b'// https://example.invalid\n'
        with self.assertRaises(ValueError):
            project(b,dict(a_id='A-062',file_id='F01',sha256=sha(b),release='held_for_review',
                           license_links='0',test_module_lines=''))


if __name__=='__main__':
    unittest.main()
