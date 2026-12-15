"""All state transitions use the isolated historical DEMO fixture, never an A120 identity."""
from transitions import *
import test_release,unittest

class Transition(unittest.TestCase):
    def setUp(self):
        self.case=test_release.Release(methodName='test_empty_rebuild')
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.fx=self.case.fx
        self.assertEqual(self.fx.auth['scope'],'demo')
        self.assertNotIn(STORE,self.fx.root.parents)

    def inputs(self):
        f=self.fx
        return self.case.inspect(),f.root,(f.tasks,f.scenes,f.matrix,f.sources),f.auth

    def compare(self,prior=None,baseline=None):
        r,files=rr.audit(self.inputs,'demo-2',False,{})
        base=self.fx.root
        ids=keyed(self.fx.tasks)
        rows,stats=compare_intake(r,files,base,self.fx.auth,evidence(base,ids),prior,baseline)
        self.assertTrue(stats['preview_only'])
        self.assertFalse(stats['release_written'])
        self.assertFalse(any(x['frozen']for x in stats['by_track'].values()))
        return keyed(rows),stats

    def before(self):
        _,files=rr.audit(self.inputs,'demo-1',True,{})
        return keyed(rr.csv_rows(files['scored.csv']),'task_id'),keyed(rr.csv_rows(files['decisions.csv']))

    def test_one_group_without_others(self):
        self.case.add('DEMO2','compile')
        self.case.sign('DEMO2')
        cases,result=self.compare()
        self.assertEqual(result['prior_comparison']['added'],['DEMO2'])
        self.assertEqual(result['prior_comparison']['action'],'first_release_review')
        self.assertEqual(result['proposed_authorized'],1)
        self.assertFalse(cases['DEMO1']['counts_as_approved'])
        self.assertEqual(result['by_track']['compile']['admitted'],1)

    def test_approval_requires_every_group_member(self):
        self.case.add('DEMO2','compile','DEMO1')
        self.case.sign('DEMO2')
        rows,result=self.compare()
        self.assertEqual(result['proposed_authorized'],0)
        self.assertIn('decisions=awaiting_group',rows['DEMO2']['validated_documents'])
        self.fx.sign('DEMO1','hold')
        self.assertEqual(self.compare()[1]['proposed_authorized'],1)

    def test_revoke_all(self):
        self.case.sign()
        before=self.before()
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO1']['sha256'])
        rows,result=self.compare(*before)
        self.assertEqual(result['credential_states']['revoked'],1)
        self.assertEqual(result['prior_comparison']['removed'],['DEMO1'])
        self.assertEqual(result['prior_comparison']['action'],'suspend_previous')

    def test_missing_authority_is_not_a_revocation(self):
        self.case.sign()
        before=self.before()
        for k in rr.AUTHOR_FILES:self.fx.auth[k].clear()
        _,result=self.compare(*before)
        self.assertEqual(result['credential_states'],{'not_attested':3})
        delta=result['prior_comparison']
        self.assertIsNone(delta['net'])
        self.assertEqual(delta['removed'],[])
        self.assertEqual(delta['unverifiable'],['DEMO1'])

    def test_changed_technical_scope(self):
        self.case.sign()
        before=self.before()
        self.fx.mutate(lambda x:x.update(goal='new goal in the illustrative fixture'))
        _,r=self.compare(*before)
        self.assertEqual(r['credential_states']['prior_scope'],2)
        self.assertEqual(r['changed_scope'],['DEMO1'])
        self.assertEqual(r['proposed_authorized'],0)

    def test_sibling_revokes_usage(self):
        self.case.add('DEMO2',group='DEMO1')
        self.fx.sign('DEMO2','hold')
        self.case.sign()
        before=self.before()
        self.fx.auth['revoked'].append(self.fx.auth['usage']['DEMO2']['sha256'])
        _,r=self.compare(*before)
        self.assertEqual(r['changed_scope'],['DEMO1','DEMO2'])
        self.assertFalse(r['cleared_groups'])
        self.assertEqual(r['proposed_authorized'],0)

    def test_returned_record(self):
        self.case.handoff(state='returned')
        row,r=self.compare()
        self.assertEqual(row['DEMO1']['handoff'],'returned')
        self.assertEqual(r['by_track']['runtime']['returned'],1)
        self.assertFalse(r['proposed_authorized'])

    def test_unattested_handoff(self):
        self.case.handoff()
        self.fx.auth['handoffs'].clear()
        _,r=self.compare()
        self.assertEqual(r['credential_states']['not_attested'],1)
        self.assertEqual(r['by_track']['runtime']['submitted_awaiting_decision'],0)

    def test_change_of_global_catalog(self):
        self.case.sign(whole=True)
        self.case.add('DEMO2')
        _,r=self.compare()
        self.assertEqual(r['credential_states']['prior_catalog'],1)
        self.assertEqual(r['proposed_authorized'],0)

    def test_prior_members(self):
        self.case.add('DEMO2','compile')
        self.case.add('DEMO3')
        self.case.add('DEMO4')
        self.case.sign()
        self.case.sign('DEMO2')
        self.case.sign('DEMO4')
        before=self.before()
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO2']['sha256'])
        self.fx.mutate(lambda t:t.update(goal='new test objective'))
        self.case.sign()
        self.case.sign('DEMO3')
        _,r=self.compare(*before)
        delta=r['prior_comparison']
        self.assertEqual((delta['net'],delta['action']),(0,'increment_review'))
        self.assertEqual(delta['added'],['DEMO3'])
        self.assertEqual(delta['removed'],['DEMO2'])
        self.assertEqual(delta['revised'],['DEMO1'])
        self.assertEqual(delta['unchanged'],['DEMO4'])

    def test_two_to_one(self):
        self.case.add('DEMO2',group='DEMO1')
        ids=['DEMO1','DEMO2']
        self.case.sign(members=ids)
        self.case.sign('DEMO2','merge',owner='DEMO1',members=ids)
        before=self.before()
        rows,r=self.compare(*before)
        self.assertEqual(r['proposed_authorized'],1)
        self.assertEqual(r['prior_comparison']['action'],'same_representatives')
        self.assertFalse(rows['DEMO2']['counts_as_approved'])

    def test_foreign_member(self):
        with self.assertRaises(ValueError):movement({},dict(DEMO1={'task_id':'DEMO2'}),True)
    def test_no_trust(self):
        with self.assertRaises(ValueError):movement({},dict(DEMO1={'task_id':'DEMO1'}),False)
    def test_changed_file_after_read(self):
        self.case.handoff()
        r,files=rr.audit(self.inputs,'demo-1',False,{})
        heads=evidence(self.fx.root,keyed(self.fx.tasks))
        (self.fx.root/'DEMO1'/'handoff.mac.json').write_bytes(b'{}')
        with self.assertRaises(ValueError):compare_intake(r,files,self.fx.root,self.fx.auth,heads)

if __name__=='__main__':unittest.main()
