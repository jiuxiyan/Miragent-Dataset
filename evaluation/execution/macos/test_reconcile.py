"""Check the real unsigned output read-only and exercise the nonzero path with disposable fixtures."""
import json
import unittest
from unittest.mock import patch

from catalog import HERE,load
import reconcile_macos as reconcile
import release
import test_release as fixture


class Recount(unittest.TestCase):
    def setUp(self):
        d=HERE/'reconciliation'
        self.rows=load(d/'roster.csv')
        self.added=load(d/'extensions.csv')
        self.info=load(d/'cut.json')

    def run_cut(self):
        return reconcile.assemble(self.rows,self.added,self.info)

    def reject(self):
        with self.assertRaises(ValueError):self.run_cut()

    def test_cumulative_unique(self):
        data=self.run_cut()
        summary=json.loads(data[HERE/'reconciliation/summary.json'])
        self.assertEqual(summary['observations']['three_arm_total'],135)
        self.assertEqual(summary['observations']['library_only'],63)
        self.assertEqual(summary['observations']['primary_rows'],816)
        self.assertIsNone(summary['formal_denominator'])
        self.assertEqual(len(summary['first_group_members']),6)
        self.assertEqual([x for x in summary['technical'] if x=='A-082'],['A-082'])

    def test_changed_group(self):
        self.rows[0]['group']=self.rows[1]['group']
        self.reject()

    def test_lost_case(self):
        self.rows.pop()
        self.reject()

    def test_duplicate_case(self):
        self.rows.append(self.rows[0])
        self.reject()

    def test_unearned_signature(self):
        self.rows[0]['signed']='True'
        self.reject()

    def test_technical_is_not_authorization(self):
        next(r for r in self.rows if r['technical']=='True')['scored']='True'
        self.reject()

    def test_scope_changed(self):
        self.rows[0]['scope_sha256']='9'*64
        self.reject()

    def test_crossed_extension(self):
        self.added[0]['a_id']='A-001'
        self.reject()

    def test_missing_extension(self):
        self.added.pop()
        self.reject()

    def test_lost_check(self):
        next(r for r in self.rows if r['technical']=='True')['required_pairs']='0'
        self.reject()

    def test_disposition_hash(self):
        self.info['dispositions_sha256']='c'*64
        self.reject()

    def test_role_swapped(self):
        def broken(path):
            rows=load(path)
            if path.name=='observations.csv' and path.parent.name=='P5.30':
                rows[0]['role']=rows[1]['role']
            return rows
        with patch.object(reconcile,'load',broken):self.reject()


class Joint(unittest.TestCase):
    def setUp(self):
        self.s=fixture.Release(methodName='test_empty_rebuild')
        self.s.setUp()
        self.addCleanup(self.s.doCleanups)

    def test_separate_objectives_same_group(self):
        s=self.s
        s.add('DEMO2','runtime','DEMO1')
        s.sign()
        self.assertEqual(s.inspect()['scores'],[])
        s.sign('DEMO2')
        self.assertEqual(len(s.inspect()['scores']),2)
        result=release.twice(s.inspect,'demo-1',True)
        self.assertEqual(json.loads(result['summary.json'])['frozen_tasks'],2)

    def test_joint_group_across_tracks(self):
        s=self.s
        s.add('DEMO2','compile','DEMO1')
        s.add('DEMO3','runtime','DEMO1')
        s.sign('DEMO2')
        s.fx.sign('DEMO1','hold')
        self.assertFalse(s.inspect()['scores'])
        s.fx.sign('DEMO3','hold')
        data=release.products(s.inspect(),'demo-2',True)
        self.assertEqual(json.loads(data['summary.json'])['track_counts']['compile']['frozen'],1)
        s.fx.auth['revoked'].append(s.fx.auth['decisions']['DEMO3']['sha256'])
        self.assertEqual(s.inspect()['scores'],[])

    def test_handoff_return_cannot_score(self):
        self.s.handoff(state='returned')
        self.s.fx.sign()
        with self.assertRaises(ValueError):self.s.inspect()

    def test_stale_group_seal(self):
        s=self.s
        s.add('DEMO2','compile','DEMO1')
        s.sign()
        s.fx.sign('DEMO2','hold')
        self.assertTrue(s.inspect()['scores'])
        s.fx.auth['usage'].pop('DEMO2')
        self.assertFalse(s.inspect()['scores'])

    def test_false_summary(self):
        r=self.s.inspect()
        r['summary']=dict(r['summary'],held=3)
        with self.assertRaises(ValueError):release.validate(r)

    def test_false_pair_total(self):
        self.s.sign()
        r=self.s.inspect()
        r['independent']['required_pairs']+=1
        with self.assertRaises(ValueError):release.validate(r)

    def test_nonzero_without_trust(self):
        self.s.sign()
        r=self.s.inspect()
        r['authority_sha256']=None
        with self.assertRaises(ValueError):release.products(r,'demo-1',True)


if __name__=='__main__':
    unittest.main()
