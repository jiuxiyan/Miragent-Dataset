"""Public inventory consistency tests. All modified records exist in memory only."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify as v


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.files=v.Input()
        self.old,self.ep=v.baseline(self.files)
        self.base=v.pilot_map(self.files)
        self.expected,_=v.additions(self.files,self.ep,self.base)
        self.scenes=deepcopy(self.expected)
        self.tasks=deepcopy(self.old)
        self.held=v.keyed(self.files.table(v.OLDER+'held.csv'))
        self.gates=v.keyed(self.files.table(v.OLDER+'gates.csv'))
        counts=Counter(r['a_id'] for r in self.expected.values())
        for i,r in self.tasks.items():r['known_scenarios']=str(counts[i])

    def compare(self):
        return v.comparisons(self.old,self.expected,self.tasks,self.scenes,self.held,self.gates)

    def test_inventory(self):
        c=self.compare()
        self.assertEqual((c['identified_scenarios'],c['cases_with_identified_scenarios']),(83,26))
        self.assertEqual((c['historical_groups'],c['isolation_groups']),(110,109))
        self.assertEqual(c['with_public_pair'],23)

    def test_duplicate_review(self):
        with self.assertRaises(ValueError):v.keyed([{'a_id':'A-001'}]*2)

    def test_removed_companion(self):
        del self.held['A-119']
        with self.assertRaises(ValueError):self.compare()

    def test_wrong_group(self):
        self.tasks['A-118']['isolation_group']='A-118'
        with self.assertRaises(ValueError):self.compare()

    def test_scope_loss(self):
        self.scenes['A-076-H59-01']['observations']='complete'
        with self.assertRaises(ValueError):self.compare()

    def test_unreviewed_signoff(self):
        self.gates['A-075']['signoff']='manual'
        with self.assertRaises(ValueError):self.compare()

    def test_foreign_source(self):
        self.scenes['A-100-P59-R']['a_id']='A-110'
        with self.assertRaises(ValueError):self.compare()

    def test_invented_target_run(self):
        self.tasks['A-062']['target_replay']='matched'
        with self.assertRaises(ValueError):self.compare()

    def test_binding_mismatch(self):
        read=self.files.js
        def changed(name):
            db=read(name)
            if name.endswith('/bindings.json'):
                db[1]['rows'][1]['source_tree_sha256']='0'*64
            return db
        self.files.js=changed
        with self.assertRaises(ValueError):v.maintenance(self.files,self.ep)

    def test_no_method_patch(self):
        x=v.maintenance(self.files,self.ep)
        self.assertEqual(x['runtime_observations']+x['compile_observations'],32)
        self.assertEqual(x['model_patch_runs'],0)
        self.assertEqual(x['new_target_runs'],0)

    def test_reject_rate(self):
        counts=self.compare()
        summary=dict(counts,version=v.VERSION,new_scenarios=10,
                     scored_by_track={'runtime':0,'compile':0},formal_review_records=0,
                     scored_tasks=0,target_replays=0,official_denominator=None,
                     frozen=False,with_legal_pair={'cases':23},repair_rate=0)
        with self.assertRaises(ValueError):v.no_freeze(summary,counts,len(self.base))


if __name__=='__main__':
    unittest.main()
