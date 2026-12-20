"""Tests only. In-memory method fixtures never furnish evidence for any measured task."""
from population import *
import fr_core as fr
import score as sc
import method_bridge as mb
import unittest,tempfile
from unittest.mock import patch
from copy import deepcopy
from contextlib import contextmanager

TEST_RUN=fr.mark(['test-only','not an evaluation'])
def toy(n):
    i=f'A-{n:03d}'
    req=[dict(kind='target',slot='sample/debug',binding=fingerprint([n,'t'])),
         dict(kind='semantic',slot='heldout',binding=fingerprint([n,'s']))]
    return fr.seal(dict(schema=fr.SCHEMA,a_id=i,group='test-only-'+str(n//2),old=fr.mark([n,0]),
        reference=fr.mark([n,1]),input=fr.mark([n,'project']),requirements=req))
def candidate(t,mode='delivered'):
    return fr.trial(t,'method',TEST_RUN,fr.mark([t,'sample'])if mode=='delivered'else None,
                    fr.mark([t,'mock',mode]),mode)
def measures(t,v,flags=('pass','pass')):
    return [fr.observation(t,v,q,f,fr.mark([q,f]))for q,f in zip(t['requirements'],flags)]
def fixture(t):
    v=candidate(t)
    rows=[]
    for q in t['requirements']:
        target=q['kind']=='target'
        measurement=dict(state='observed',stage='run',engine='miri'if target else 'semantic',
             checks_intact=True,compiled_tree=v['source'],after_tree=v['source'],check_binding=q['binding'],
             code=0,stdout=EMPTY,stderr=EMPTY,profile='debug',environment=fr.mark('sample-environment'),
             client=fr.mark('sample-input'),lock=fr.mark('sample-lock'),postcondition=True,
             selector=fr.mark('sample-job')if target else q['binding'])
        rows.append(dict(a_id=t['a_id'],task=t['id'],trial=v['id'],source=v['source'],slot=q['slot'],
                    binding=q['binding'],measurement=measurement))
    req=sc.plan([t],TEST_RUN,{t['a_id']:v})
    result=dict(schema=fr.SCHEMA,suite=req['suite'],run=TEST_RUN,request=fr.mark(req),observations=rows)
    return v,req,result

class Rules(unittest.TestCase):
    def setUp(self):
        self.t=toy(1)
        self.v=candidate(self.t)
        self.data=measures(self.t,self.v)
    def test_pass_both(self):
        self.assertIs(fr.decide(self.t,self.v,self.data)['credit'],True)
    def test_method_does_not_decide(self):
        for rows in ([],self.data[:1],self.data[1:]):
            self.assertIsNone(fr.decide(self.t,self.v,rows)['credit'])
    def test_known_failures(self):
        for flag in ('miri_error','build_rejected','program_abort','wrong_result'):
            self.assertFalse(fr.decide(self.t,self.v,measures(self.t,self.v,(flag,'pass')))['credit'])
        for flag in ('build_rejected','program_abort','wrong_result','behavior_changed'):
            self.assertFalse(fr.decide(self.t,self.v,measures(self.t,self.v,('pass',flag)))['credit'])
    def test_no_solution(self):
        for state in fr.NO_RESULT:
            v=candidate(self.t,state)
            self.assertIs(fr.decide(self.t,v,[])['credit'],False)
            with self.assertRaises(ValueError):fr.decide(self.t,v,measures(self.t,v))
    def test_incomplete(self):
        for reason in fr.UNRESOLVED:
            self.assertIsNone(fr.decide(self.t,self.v,measures(self.t,self.v,('pass',reason)))['credit'])
    def test_substitution(self):
        for key in ('task','trial','source','slot','binding','verdict','evidence'):
            bad=deepcopy(self.data)
            bad[0][key]='different'
            with self.assertRaises(ValueError):fr.decide(self.t,self.v,bad)
    def test_duplicate_slot(self):
        with self.assertRaises(ValueError):fr.decide(self.t,self.v,self.data*2)
    def test_reused_evidence(self):
        self.data[1]['evidence']=self.data[0]['evidence']
        with self.assertRaises(ValueError):fr.decide(self.t,self.v,self.data)
    def test_no_denominator_change(self):
        tasks=[self.t,toy(2),toy(3)]
        trials=[(self.v,self.data),(candidate(tasks[1],'no_patch'),[])]
        r=fr.aggregate(tasks,trials,TEST_RUN)
        self.assertEqual((r['denominator'],r['fixed'],r['failed'],r['rate']),(3,1,1,None))
        self.assertEqual(r['missing'],[tasks[-1]['a_id']])
        v=candidate(tasks[2])
        aggregate=fr.aggregate(tasks,trials+[(v,measures(tasks[2],v))],TEST_RUN)
        self.assertEqual(aggregate['rate'],2/3)
        self.assertEqual(sc.grouped(tasks,aggregate)['group_macro_rate'],.75)
    def test_no_calibration_substitution(self):
        for role in ('original','reference'):
            v=fr.trial(self.t,role,TEST_RUN,self.t['old'if role=='original'else role],fr.mark(role))
            with self.assertRaises(ValueError):fr.aggregate([self.t],[(v,measures(self.t,v))],TEST_RUN)
    def test_no_cross_run(self):
        with self.assertRaises(ValueError):fr.aggregate([self.t],[(self.v,self.data)],fr.mark('other'))
    def test_no_duplicate_trial(self):
        with self.assertRaises(ValueError):fr.aggregate([self.t],[(self.v,self.data)]*2,TEST_RUN)
    def test_duplicate_json(self):
        with self.assertRaises(ValueError):sc.read_json(b'{"flag":0,"flag":1}')
        with self.assertRaises(ValueError):sc.read_json(b'{"rate":NaN}')
    def test_sealed_suite(self):
        with self.assertRaises(ValueError):sc.allowed_suite([toy(2)],fr.mark([self.t['id']]))
        changed=deepcopy(self.t)
        changed['requirements'].pop()
        with self.assertRaises(ValueError):fr.validate(changed)
    def test_projection_integrity(self):
        base=b'one\nprivate\ntwo\n'
        original=b'one\n       \ntwo\n'
        meta=dict(original=sha(base),visible=sha(original),lines=4,editable=[[1,1],[3,3]])
        self.assertEqual(mb.overlay(meta,base,original,b'new\n       \ntwo\n'),sha(b'new\nprivate\ntwo\n'))
        with self.assertRaises(mb.InvalidEdit):mb.overlay(meta,base,original,b'one\nreplace\ntwo\n')
        with self.assertRaises(mb.InvalidEdit):mb.overlay(meta,base,original,b'')
    def test_selection_requires_original(self):
        with self.assertRaises(ValueError):mb.select(dict(source_file='f',original_code='a',
            original_report={'passed':True},attempts=[]))
    def test_selection_requires_consistency(self):
        sample=dict(original_code='base',source_file='f',original_report={'passed':False},
            attempts=[dict(status='miri_passed',fixed_code='candidate',miri_report={'passed':False})])
        with self.assertRaises(ValueError):mb.select(sample)

class Importer(unittest.TestCase):
    def setUp(self):
        self.t=toy(1)
        self.v,self.req,self.doc=fixture(self.t)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store=Path(self.tmp.name).resolve()
        (self.store/'objects').mkdir()
        self.doc['observations'][0]['measurement']['stderr']=self.object(b'cargo-miri runner unit-test')
    def object(self,b):
        (self.store/'objects'/sha(b)).write_bytes(b)
        return sha(b)
    def evaluate(self,pin=None):
        raw=encoded(self.doc)
        (self.store/'manifest.json').write_bytes(raw)
        q=self.t['requirements'][0]
        expected={q['binding']:dict(a_id=self.t['a_id'],task=self.t['id'],slot=q['slot'],
            profile='debug',client=fr.mark('sample-input'),selector=fr.mark('sample-job'))}
        with patch.object(sc,'goal_map',return_value=expected),patch.object(sc,'semantic_match',
                side_effect=lambda t,m,out:out==b''):
            result=sc.ingest([self.t],self.req,{self.t['a_id']:self.v},self.store,pin or sha(raw))
        return fr.decide(self.t,self.v,result[self.t['a_id']])
    def test_pinned(self):
        self.assertIs(self.evaluate()['credit'],True)
        with self.assertRaises(ValueError):self.evaluate(fr.mark('incorrect'))
    def test_failed_semantic(self):
        self.doc['observations'][1]['measurement']['stdout']=self.object(b'new behavior')
        self.assertEqual(self.evaluate()['outcome'],'failed_semantic')
    def test_engine_errors(self):
        obs=self.doc['observations'][0]['measurement']
        obs['code']=1
        obs['stderr']=self.object(b'error: Undefined Behavior')
        self.assertEqual(self.evaluate()['outcome'],'failed_target')
        obs['stderr']=self.object(b'unsupported operation')
        self.assertIsNone(self.evaluate()['credit'])
        obs['stage']='build'
        obs['postcondition']=False
        obs['stderr']=self.object(b'error: could not build')
        self.assertIs(self.evaluate()['credit'],False)
        obs['stderr']=self.object(b'error: failed to download')
        self.assertIsNone(self.evaluate()['credit'])
    def test_mutated_object(self):
        h=self.object(b'saved')
        self.doc['observations'][0]['measurement']['stderr']=h
        (self.store/'objects'/h).write_bytes(b'altered')
        with self.assertRaises(ValueError):self.evaluate()
    def test_infrastructure(self):
        self.doc['observations'][0]['measurement']=dict(state='infra_error',report=self.object(b'not available'))
        self.assertIsNone(self.evaluate()['credit'])
    def test_duplicate(self):
        self.doc['observations']*=2
        with self.assertRaises(ValueError):self.evaluate()
    def test_spoofed_verdict(self):
        self.doc['observations'][0]['verdict']='pass'
        with self.assertRaises(ValueError):self.evaluate()
    def test_wrong_history_binding(self):
        for key in ('a_id','trial','task','source','slot','binding'):
            _,_,self.doc=fixture(self.t)
            self.doc['observations'][0][key]=fr.mark(key)
            with self.assertRaises(ValueError):self.evaluate()
    def test_mixed_tree(self):
        for key in ('compiled_tree','after_tree','check_binding','profile','client','selector','engine','checks_intact'):
            _,_,self.doc=fixture(self.t)
            self.doc['observations'][0]['measurement'][key]=fr.mark(key)
            with self.assertRaises(ValueError):self.evaluate()
    def test_mismatched_run(self):
        for key in ('schema','suite','run','request'):
            _,_,self.doc=fixture(self.t)
            self.doc[key]=fr.mark(key)
            with self.assertRaises(ValueError):self.evaluate()
    def test_self_attestation(self):
        self.doc['observations'][0]['measurement']={'passed':True}
        with self.assertRaises(ValueError):self.evaluate()
    def test_wrong_type(self):
        self.doc['observations'][0]['measurement']['code']=True
        with self.assertRaises(ValueError):self.evaluate()
    def test_symlink(self):
        h=self.object(b'saved')
        p=self.store/'objects'/h
        p.rename(self.store/'other')
        p.symlink_to(self.store/'other')
        self.doc['observations'][0]['measurement']['stderr']=h
        with self.assertRaises(ValueError):self.evaluate()
    def test_no_published_measurements(self):
        self.doc['observations'].pop()
        self.assertIsNone(self.evaluate()['credit'])

class ActiveSuite(unittest.TestCase):
    def test_empty(self):
        tasks=sc.suite('fr-1')
        record=dict(schema=fr.SCHEMA,suite=sc.RELEASE,run=TEST_RUN,submissions=[])
        doc=sc.score(tasks,record)
        self.assertIsNone(doc['rate'])
        self.assertEqual(doc['denominator'],len(tasks))
        self.assertEqual(doc['unresolved'],sorted(t['a_id']for t in tasks))
    def test_accounting(self):
        tasks=sc.suite('fr-1')
        record=dict(schema=fr.SCHEMA,suite=sc.RELEASE,run=TEST_RUN,submissions=[dict(
            a_id=t['a_id'],state='no_patch',method_receipt=fr.mark(['test',t['id']]))for t in tasks])
        doc=sc.score(tasks,record)
        self.assertEqual((doc['failed'],doc['denominator'],doc['unresolved']),(len(tasks),len(tasks),[]))
        added=deepcopy(record)
        added['submissions'].append(record['submissions'][0])
        with self.assertRaises(ValueError):sc.score(tasks,added)

def tests():
    s=unittest.TestSuite()
    for c in (Rules,Importer,ActiveSuite):s.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(c))
    return s
def verify():
    result=unittest.TextTestRunner(verbosity=1).run(tests())
    require(result.wasSuccessful(),'regression in importer or scorer')
    return result.testsRun
if __name__=='__main__':verify()
