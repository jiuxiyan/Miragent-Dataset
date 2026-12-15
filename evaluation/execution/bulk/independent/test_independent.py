"""All negative examples are in memory. No source data or decision is modified."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

mod = importlib.util.spec_from_file_location('bulk_independent',Path(__file__).with_name('verify.py'))
v = importlib.util.module_from_spec(mod)
mod.loader.exec_module(v)


class TestCutoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.hashes = v.read_inputs()

    def setUp(self):
        t,s,r,_ = v.derive(deepcopy(self.data))
        self.t,self.s,self.r = list(t.values()),list(s.values()),r

    def reject(self):
        with self.assertRaises(ValueError):
            v.verify(self.t,self.s,self.r)

    def test_no_order_dependency_in_public_tables(self):
        res = v.verify(self.t[::-1],self.s[::-1],self.r)
        self.assertEqual(len(res['proposed_pairs']),23)
        self.assertEqual(res['required_pairs'],0)
        self.assertEqual([len(res['unapproved'][k]) for k in v.TRACKS],[116,4])
        self.assertEqual(res['scored_by_track'],dict(runtime=[],compile=[]))
        self.assertIsNone(res['official_denominator'])

    def test_source_swap(self):
        self.t[0]['source_sha256'] = self.t[1]['source_sha256']
        self.reject()

    def test_group_exchange(self):
        self.t[0]['isolation_group'],self.t[1]['isolation_group'] = self.t[1]['isolation_group'],self.t[0]['isolation_group']
        self.reject()

    def test_duplicate_case(self):
        self.t[-1] = self.t[0]
        self.reject()

    def test_status_swap_without_count_change(self):
        first = self.t[0]
        other = next(x for x in self.t if x['status']!=first['status'])
        first['status'],other['status'] = other['status'],first['status']
        self.reject()

    def test_disposition_without_signature(self):
        self.t[0]['decision'] = 'exclude'
        self.reject()

    def test_scenario_count_drift(self):
        self.t[0]['known_scenarios'] = str(int(self.t[0]['known_scenarios'])+1)
        self.reject()

    def test_scenario_owner_swap(self):
        self.s[0]['a_id'] = next(t['a_id'] for t in self.t if t['a_id']!=self.s[0]['a_id'])
        self.reject()

    def test_scenario_configuration_drift(self):
        self.s[0]['configurations'] = 'mismatch'
        self.reject()

    def test_scenario_evidence_drift(self):
        self.s[0]['evidence'] = 'unregistered.csv'
        self.reject()

    def test_unsigned_configuration(self):
        self.r['rows'][0]['required'] = [['A-119-C01','baseline']]
        self.reject()

    def test_signoff_change(self):
        self.r['rows'][0]['signed'] = True
        self.reject()

    def test_duplicate_report_row_preserves_counts(self):
        self.r['rows'][-1] = self.r['rows'][0]
        self.reject()

    def test_scores_injection(self):
        self.r['scores'].append({'task_id':'A-119'})
        self.reject()

    def test_independent_digest_change(self):
        self.r['independent']['dispositions_sha256'] = '0'*64
        self.reject()

    def test_foreign_track_in_new_scenarios(self):
        changed = deepcopy(self.data)
        changed['bulk/q2/new_scenarios.csv'] = [dict(a_id='A-119',scenario_id='A-119-DUMMY')]
        with self.assertRaises(ValueError):
            v.derive(changed)

    def test_new_scenario_and_conflict(self):
        changed = deepcopy(self.data)
        for key in list(changed):
            if key.endswith(('/conflicts.csv','/new_scenarios.csv','/history.csv')):
                del changed[key]
        changed['bulk/q2/new_scenarios.csv'] = [
            dict(a_id='A-005',scenario_id='A-005-DUMMY',role='target',configurations='test',
                 observations='test',evidence='history.csv')]
        changed['bulk/q2/history.csv'] = [dict(changed['bulk/q2/new_scenarios.csv'][0],
            origin='archived_only', decision='hold', scoring='no')]
        changed['bulk/q3a/conflicts.csv'] = [dict(a_id='A-011',reason='test',next_step='test')]
        with patch.object(v,'read_inputs',return_value=(changed,{})):
            t,s,r,_ = v.derive(changed)
            self.assertEqual(s['A-005-DUMMY']['origin'],'p516_history')
            self.assertEqual(s['A-005-DUMMY']['evidence'],'bulk/q2/history.csv')
            self.assertEqual(t['A-011']['status'],'阻塞')
            self.assertEqual(v.verify(list(t.values()),list(s.values()),r)['conflicts'],['A-011'])
            t['A-011']['status']='待复核'
            with self.assertRaises(ValueError):
                v.verify(list(t.values()),list(s.values()),r)

    def test_history_configuration_drift(self):
        changed = deepcopy(self.data)
        x = dict(a_id='A-005',scenario_id='A-005-DUMMY',role='target',configurations='test',
                 observations='test',evidence='history.csv')
        changed['bulk/q2/new_scenarios.csv'] = [x]
        changed['bulk/q2/history.csv'] = [dict(x,origin='archived_only',decision='hold',scoring='no',
                                                configurations='different')]
        with self.assertRaises(ValueError):
            v.derive(changed)

    def test_duplicate_proposed_pair(self):
        changed = deepcopy(self.data)
        pairs = changed['admission/review/configurations.csv']
        pairs[0] = pairs[1]
        with self.assertRaises(ValueError):
            v.derive(changed)

    def test_duplicate_extension_identity(self):
        changed = deepcopy(self.data)
        x = dict(a_id='A-005',scenario_id='A-005-DUMMY',role='target',configurations='test',
                 observations='test',evidence='history.csv')
        changed['bulk/q2/new_scenarios.csv'] = [x,x]
        with self.assertRaises(ValueError):
            v.derive(changed)


if __name__=='__main__':
    unittest.main()
