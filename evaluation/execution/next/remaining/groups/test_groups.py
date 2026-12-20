"""No private index required. Perturb sanitized aggregate records only."""
import sys
from pathlib import Path
import json
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit


class GroupTests(unittest.TestCase):
    def setUp(self):
        self.snapshot=json.loads((audit.HERE/'metadata.json').read_bytes())

    def test_assignment(self):
        d=audit.generate(self.snapshot)
        self.assertEqual(len(d['cases.csv']),19)
        self.assertEqual(len(d['usage.csv']),120)
        self.assertEqual(sum(r['comparison']=='compared' for r in d['comparisons.csv']),11)
        self.assertEqual({r['a_id'] for r in d['cases.csv'] if r['boundary_action']=='merge_review'},
                         {'A-039','A-040','A-041'})
        self.assertEqual({r['approved_merge'] for r in d['cases.csv']},{'no'})

    def test_foreign_record(self):
        self.assertIsNone(audit.owner([('case_id','x')],{'a'},{'x':'b'}))
        self.assertIsNone(audit.owner([('case_id','x')],{'a','b'},{'x':'a'}))
        self.assertIsNone(audit.owner([('case_id','x'),('case_id','y')],{'a'},{'x':'a'}))

    def test_usage_distinctions(self):
        flags=audit.object_fields([('prompt_allowed',True),('no_actual_agent_prompt_or_rag_built',True)])
        self.assertEqual(flags,{'access_permitted','no_prompt_built'})
        self.assertEqual(audit.object_fields([('method_tuning',True)]),{'train_yes'})
        self.assertEqual(audit.object_fields([('miragent_runs',2)]),{'run_yes'})
        self.assertEqual(audit.object_fields([('llm_provenance',{})]),{'llm_context'})

    def test_unknown_tuning(self):
        self.snapshot['counts']['A-063']['train_yes']=1
        with self.assertRaises(ValueError):
            audit.generate(self.snapshot)

    def test_empty_input_is_not_no_overlap(self):
        row=next(r for r in self.snapshot['overlap'] if r['isolation_group']=='A-039')
        row['comparison']='compared'
        with self.assertRaises(ValueError):
            audit.generate(self.snapshot)

    def test_wrong_pair(self):
        self.snapshot['overlap'][0]['same_entries']=1
        with self.assertRaises(ValueError):
            audit.generate(self.snapshot)

    def test_missing_pair(self):
        self.snapshot['overlap'].pop()
        with self.assertRaises(ValueError):
            audit.generate(self.snapshot)


if __name__=='__main__':
    unittest.main()
