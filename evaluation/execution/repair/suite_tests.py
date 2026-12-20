"""Regression tests for the expanded population. All simulated submissions stay in memory."""
from copy import deepcopy
import unittest
import fr_tests as base
import score as sc
import fr_core as fr
from population import *

class MissingExecution(unittest.TestCase):
    def setUp(self):
        self.f=base.Importer()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.m=self.f.doc['observations'][0]['measurement']
    def test_no_execution_trace(self):
        for code in (0,1):
            self.m['code']=code
            self.m['stderr']=EMPTY
            self.assertIsNone(self.f.evaluate()['credit'])
    def test_stdout_cannot_substitute(self):
        self.m['stdout']=self.m['stderr']
        self.m['stderr']=EMPTY
        self.assertIsNone(self.f.evaluate()['credit'])
    def test_no_selected_tests(self):
        self.m['stdout']=self.f.object(b'test result: ok. 0 passed; 0 failed; 1 filtered out')
        self.assertIsNone(self.f.evaluate()['credit'])
    def test_validation_failure(self):
        self.m['postcondition']=False
        self.assertFalse(self.f.evaluate()['credit'])
    def test_panic_rejected(self):
        self.m['stderr']=self.f.object(b'cargo-miri runner unit-test\npanicked at unit-test')
        self.m['code']=101
        self.assertFalse(self.f.evaluate()['credit'])
    def test_wrong_test_binding(self):
        self.m['selector']=fr.mark(['wrong selector'])
        with self.assertRaises(ValueError):self.f.evaluate()
    def test_wrong_process_stage(self):
        self.m['stage']='build'
        with self.assertRaises(ValueError):self.f.evaluate()
    def test_wrong_program(self):
        self.m['compiled_tree']=fr.mark(['different input'])
        with self.assertRaises(ValueError):self.f.evaluate()

class Population(unittest.TestCase):
    def setUp(self):
        self.full=sc.suite('fr-5')
        self.first=sc.suite('fr-4')
        self.envelope=dict(schema=fr.SCHEMA,run=base.TEST_RUN,suite=sc.RELEASES['fr-5'][1],submissions=[])
    def submit(self,tasks):
        self.envelope['submissions']=[dict(a_id=t['a_id'],state='no_patch',
             method_receipt=fr.mark(['test-only',t['id']]))for t in tasks]
        return sc.score(self.full,self.envelope)
    def test_nested_scopes(self):
        for prev,label in zip(('fr-1','fr-2','fr-3','fr-4'),('fr-2','fr-3','fr-4','fr-5')):
            self.assertLess({q['id']for q in sc.suite(prev)},{q['id']for q in sc.suite(label)})
    def test_one_arm_complete(self):
        r=self.submit(self.first)
        self.assertIsNone(r['rate'])
        self.assertIsNone(r['group_macro_rate'])
        self.assertEqual(r['by_calibration']['paired']['rate'],0)
        self.assertIsNone(r['by_calibration']['original_only']['rate'])
        self.assertEqual(r['by_calibration']['paired']['suite'],sc.RELEASES['fr-4'][1])
        self.assertEqual(len(r['unresolved']),31)
    def test_full_population(self):
        r=self.submit(self.full)
        self.assertEqual((r['denominator'],r['fixed'],r['failed'],r['unresolved']),(107,0,107,[]))
        self.assertEqual(r['rate'],0)
        self.assertEqual(r['group_count'],99)
        self.assertEqual(sum(q['denominator']for q in r['by_calibration'].values()),107)
    def test_one_missing(self):
        r=self.submit(self.full[:-1])
        self.assertIsNone(r['rate'])
        self.assertEqual(r['missing'],[self.full[-1]['a_id']])
        self.assertEqual(r['denominator'],107)
    def test_wrong_release(self):
        with self.assertRaises(ValueError):sc.score(self.first,self.envelope)
    def test_slot_missing(self):
        t=next(t for t in self.full if t['a_id']=='A-076')
        v=base.candidate(t)
        rows=[fr.observation(t,v,q,'pass',fr.mark([q,'fixture']))for q in t['requirements']]
        self.assertEqual(len(rows),7)
        for j in range(len(rows)):
            self.assertIsNone(fr.decide(t,v,rows[:j]+rows[j+1:])['credit'])
    def test_nonruntime_rejected(self):
        for i in sorted(SCORES|HELD|set(get(85,'summary.json')['remaining'])):
            self.envelope['submissions']=[dict(a_id=i,state='no_patch',method_receipt=fr.mark(i))]
            with self.assertRaises(ValueError):sc.score(self.full,self.envelope)
    def test_no_implicit_missing_submission(self):
        r=self.submit([])
        self.assertFalse(r['fixed']or r['failed'])
        self.assertEqual(len(r['missing']),107)
    def test_submitted_outcome_not_trusted(self):
        self.submit(self.full[:1])
        self.envelope['submissions'][0]['credit']=True
        with self.assertRaises(ValueError):sc.score(self.full,self.envelope)
    def test_suite_tamper(self):
        t=deepcopy(self.full)
        t[-1]['requirements'][-1]['slot']='other'
        with self.assertRaises(ValueError):sc.allowed_suite(t,self.envelope['suite'])

if __name__=='__main__':unittest.main()
