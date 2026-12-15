"""Behavioral regression tests use only temporary DEMO files isolated by the macOS intake fixtures."""
import unittest
from rolling import *
import test_release

class Recount(unittest.TestCase):
    def setUp(self):
        self.case=test_release.Release(methodName='test_empty_rebuild')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.fx=self.case.fx

    def inputs(self):
        f=self.fx
        return self.case.inspect(),f.root,(f.tasks,f.scenes,f.matrix,f.sources),f.auth

    def build(self,freeze=False,prior=None):
        return audit(self.inputs,'demo-2'if prior else 'demo-1',freeze,prior or {})

    def test_no_approval(self):
        a,_=self.build()
        self.assertEqual(a['technical'],1)
        self.assertEqual(a['summary']['authorized_tasks'],0)
        with self.assertRaises(ValueError):self.build(True)

    def test_untrusted_usage(self):
        self.fx.auth['usage'].clear()
        self.assertEqual(self.build()[0]['groups_cleared'],0)

    def test_ready_is_distinct_from_handoff(self):
        self.case.handoff()
        result=self.build()[0]
        self.assertEqual(result['handoff_count'],1)
        self.assertEqual(result['summary']['track_counts']['runtime']['submitted_awaiting_decision'],1)
        self.assertEqual(result['summary']['track_counts']['runtime']['ready_awaiting_handoff'],0)
        self.assertEqual(result['summary']['frozen_tasks'],0)

    def test_cross_track_signed_hold(self):
        self.case.add('DEMO2','compile','DEMO1')
        self.case.sign('DEMO2')
        self.assertEqual(self.build()[0]['summary']['authorized_tasks'],0)
        self.fx.sign('DEMO1','hold')
        summary=self.build(True)[0]['summary']
        self.assertEqual(summary['track_counts']['compile']['frozen'],1)
        self.assertEqual(summary['track_counts']['runtime']['frozen'],0)
        self.assertEqual(summary['changes'],{'added':1})

    def test_development_in_same_group(self):
        self.case.add('DEMO2',group='DEMO1')
        self.case.sign()
        self.fx.sign('DEMO2','development')
        self.assertEqual(self.build()[0]['summary']['authorized_tasks'],0)

    def test_merger_and_revocation(self):
        self.case.add('DEMO2',group='DEMO1')
        keys=['DEMO1','DEMO2']
        self.case.sign(members=keys)
        self.case.sign('DEMO2','merge',members=keys,owner='DEMO1')
        a,_=self.build(True)
        self.assertEqual(a['summary']['frozen_tasks'],1)
        self.assertEqual(a['independent']['required_pairs'],12)
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO2']['sha256'])
        self.assertEqual(self.build()[0]['summary']['authorized_tasks'],0)
        with self.assertRaises(ValueError):self.build(True)

    def test_cross_track_merge(self):
        self.case.add('DEMO2','compile','DEMO1')
        ids=['DEMO1','DEMO2']
        self.case.sign(members=ids)
        self.case.sign('DEMO2','merge',members=ids,owner='DEMO1')
        with self.assertRaises(ValueError):self.build(True)

    def test_partial_change(self):
        self.case.add('DEMO2','compile')
        self.case.add('DEMO3')
        self.case.sign()
        self.case.sign('DEMO2')
        a,files=self.build(True)
        self.assertEqual(a['summary']['frozen_tasks'],2)
        prior=keyed(csv_rows(files['scored.csv']),'task_id')
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO2']['sha256'])
        self.fx.mutate(lambda d:d.update(goal='changed normal scope'))
        self.case.sign()
        self.case.sign('DEMO3')
        summary=self.build(True,prior)[0]['summary']
        self.assertEqual(summary['changes'],dict(removed=1,added=1,revised=1))
        self.assertEqual(summary['net_change'],0)

    def test_two_separate_objectives(self):
        self.case.add('DEMO2',group='DEMO1')
        self.case.sign()
        self.case.sign('DEMO2')
        self.assertEqual(self.build(True)[0]['summary']['frozen_tasks'],2)

    def test_same_objective_twice(self):
        self.case.add('DEMO2')
        self.case.sign()
        self.case.sign('DEMO2',objective_sha256=fingerprint('DEMO1'))
        with self.assertRaises(ValueError):self.build(True)

    def test_invalidate_changed_packet(self):
        self.case.sign()
        self.fx.mutate(lambda d:d.update(goal='another scope'))
        r,_=self.build()
        self.assertEqual((r['handoff_count'],r['summary']['authorized_tasks']),(0,0))

    def test_tampered_required_set(self):
        self.case.sign()
        r,root,series,auth=self.inputs()
        r['rows'][0]['required'].pop()
        with self.assertRaises(ValueError):independent(r,root,series,auth)

    def test_untrusted_count_even_with_updated_checksums(self):
        self.case.sign()
        _,files=self.build(True)
        info=json_bytes(files['summary.json'])
        info['frozen_tasks']=2
        files['summary.json']=encoded(info)
        sums=json_bytes(files['digests.json'])
        sums['summary.json']=sha(files['summary.json'])
        files['digests.json']=encoded(sums)
        with self.assertRaises(ValueError):check_files(files,self.inputs()[0],'demo-1',True,{})

    def test_changed_identity(self):
        self.case.sign()
        r,root,series,auth=self.inputs()
        r['rows'][0]['scope_sha256']=fingerprint('wrong scope')
        with self.assertRaises(ValueError):independent(r,root,series,auth)

    def test_unknown_member(self):
        self.case.add('DEMO2',group='DEMO1')
        self.fx.auth['usage'].pop('DEMO2')
        self.assertEqual(self.build()[0]['independent']['summary']['ready'],0)

    def test_unsigned_case_is_not_production(self):
        with self.assertRaises(ValueError):audit(self.inputs,'v1-candidate.5',False,{})

if __name__=='__main__':unittest.main()
