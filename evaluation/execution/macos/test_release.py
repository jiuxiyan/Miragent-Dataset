"""Isolated fixtures exercise publishing without production credentials or benchmark inputs."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from intake import evaluate, gate, platform
from catalog import fingerprint, load, sha
from release import products, twice
import test_check as prior


class Release(unittest.TestCase):
    def setUp(self):
        self.fx=prior.IntakeTests(methodName='test_unsigned')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.fx.auth['handoffs']={}
        self.fx.auth['scope']='demo'
        self.mac('DEMO1')

    def mac(self,i):
        d=self.fx.root/i
        doc=load(d/'packet.bulk.json')
        for cfg,p in doc['profiles'].items():
            p['environment'].update(platform())
            for ref in [p['calibration']]+[item[side] for item in p['checks'].values() for side in ('old','reference')]:
                payload=load(d/ref['file'])
                payload['environment']=fingerprint(p['environment'])
                ref.update(prior.save(d,ref['file'],payload))
        prior.save(d,'packet.bulk.json',doc)

    def add(self,i,track='runtime',group=None):
        self.fx.add(i,track,group)
        self.mac(i)

    def inspect(self):
        f=self.fx
        return evaluate(f.root,(f.tasks,f.scenes,f.matrix,f.sources),f.auth,demo=True)

    def handoff(self,i='DEMO1',state='submitted'):
        d=self.fx.root/i
        result,records=self.fx.run_scan()
        receipt=dict(scope='demo',a_id=i,seal=records[i]['seal'],state=state,
                     basis='example only',at='2026-12-15T00:00:00Z',evidence=prior.save(d,'delivery',i+'-example'))
        self.fx.auth['handoffs'][i]=prior.save(d,'handoff.mac.json',receipt)

    def sign(self,i='DEMO1',decision='admit',**kw):
        self.handoff(i)
        self.fx.sign(i,decision,**kw)

    def test_empty_rebuild(self):
        f=twice(self.inspect,'demo-1',False)
        s=json.loads(f['summary.json'])
        self.assertEqual(s['frozen_tasks'],0)
        self.assertIsNone(s['track_counts']['runtime']['official_denominator'])
        self.assertEqual(s['track_counts']['runtime']['ready_awaiting_handoff'],1)
        with self.assertRaises(ValueError):products(self.inspect(),'demo-2',True)

    def test_partial_two_track_freeze(self):
        self.add('DEMO2','compile')
        self.add('DEMO3')
        self.sign()
        first=twice(self.inspect,'demo-1',True)
        self.assertEqual(json.loads(first['summary.json'])['frozen_tasks'],1)
        self.sign('DEMO2')
        self.handoff('DEMO3','returned')
        f=twice(self.inspect,'demo-2',True)
        s=json.loads(f['summary.json'])
        self.assertEqual(s['frozen_tasks'],2)
        self.assertEqual(s['track_counts']['runtime']['returned'],1)
        self.assertEqual(s['track_counts']['compile']['official_denominator'],1)
        self.assertEqual(json.loads(f['independent.json'])['required_pairs'],12)

    def test_only_compile(self):
        self.add('DEMO2','compile')
        self.sign('DEMO2')
        s=json.loads(products(self.inspect(),'demo-1',True)['summary.json'])
        self.assertEqual(s['track_counts']['runtime']['official_denominator'],0)
        self.assertEqual(s['track_counts']['compile']['official_denominator'],1)

    def test_demo_version_forbidden(self):
        self.sign()
        with self.assertRaises(ValueError): products(self.inspect(),'v1.0',True)

    def test_mac_pin(self):
        self.fx.mutate(lambda p:p['profiles']['debug']['environment'].update(target='other-platform'))
        self.assertFalse(self.inspect()['rows'][0]['technical'])

    def test_missing_delivery(self):
        self.fx.sign()
        with self.assertRaises(ValueError): self.inspect()

    def test_revoked_delivery(self):
        self.sign()
        self.fx.auth['revoked'].append(self.fx.auth['handoffs']['DEMO1']['sha256'])
        with self.assertRaises(ValueError):self.inspect()

    def test_returns_not_scored(self):
        self.handoff(state='returned')
        self.assertFalse(self.inspect()['scores'])

    def test_group_merge_and_revoke(self):
        self.add('DEMO2','runtime','DEMO1')
        members=['DEMO1','DEMO2']
        self.sign(members=members)
        self.assertEqual(self.inspect()['scores'],[])
        self.sign('DEMO2','merge',owner='DEMO1',members=members)
        self.assertEqual(len(self.inspect()['scores']),1)
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO2']['sha256'])
        self.assertEqual(self.inspect()['scores'],[])

    def test_joint_scope_signed_hold(self):
        self.add('DEMO2','runtime','DEMO1')
        self.sign()
        self.assertFalse(self.inspect()['scores'])
        self.fx.sign('DEMO2','hold')
        self.assertEqual(len(self.inspect()['scores']),1)

    def test_changed_other_group_keeps_scope(self):
        self.sign()
        self.add('DEMO2')
        self.assertEqual(len(self.inspect()['scores']),1)

    def test_unknown_usage(self):
        self.fx.auth['usage'].clear()
        r=self.inspect()['rows'][0]
        self.assertTrue(r['technical'])
        self.assertFalse(r['ready'])

    def test_stale_after_edit(self):
        self.sign()
        self.fx.mutate(lambda p:p.update(goal='different scope'))
        r=self.inspect()
        self.assertFalse(r['scores'])
        self.assertEqual(r['rows'][0]['handoff'],'none')

    def test_inconsistent_count(self):
        self.sign()
        r=self.inspect()
        r['independent']['summary']['runtime']=8
        with self.assertRaises(ValueError):products(r,'demo-1',True)

    def test_swapped_identity(self):
        self.sign()
        r=self.inspect()
        r['rows'][0]['track']='compile'
        with self.assertRaises(ValueError):products(r,'demo-1',True)

    def test_duplicate_objective(self):
        self.add('DEMO2')
        self.sign()
        self.sign('DEMO2',objective_sha256=fingerprint('DEMO1'))
        with self.assertRaises(ValueError):self.inspect()

    def test_rebuild_detects_changes(self):
        self.sign()
        first=self.inspect()
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO1']['sha256'])
        second=self.inspect()
        records=iter([first,second])
        with self.assertRaises(ValueError):twice(lambda:next(records),'demo-1',False)

    def test_release_delta(self):
        self.add('DEMO2')
        self.sign()
        self.sign('DEMO2')
        first=products(self.inspect(),'demo-1',True)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'scored.csv'
            p.write_bytes(first['scored.csv'])
            previous={r['task_id']:r for r in load(p)}
        self.fx.auth['revoked'].append(self.fx.auth['decisions']['DEMO2']['sha256'])
        after=products(self.inspect(),'demo-2',True,previous)
        s=json.loads(after['summary.json'])
        self.assertEqual(s['net_change'],-1)
        self.assertEqual(s['changes'],{'removed':1,'unchanged':1})

    def test_untrusted_authority(self):
        with self.assertRaises(ValueError):
            gate.trust(self.fx.root/'DEMO1'/'usage.bulk.json',fingerprint('x'),self.fx.root)


if __name__=='__main__':
    unittest.main()
