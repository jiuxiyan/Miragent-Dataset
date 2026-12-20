"""No production writes. All nonzero examples live under TemporaryDirectory."""
import json
from pathlib import Path
import tempfile
import unittest

from check import (inspect, encoded, fingerprint, SIX, sha, trust, rescan, SCOPE, baseline)


def save(folder,name,value):
    raw=encoded(value)
    (folder/name).write_bytes(raw)
    return dict(file=name,sha256=sha(raw))


class IntakeTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()/'cases'
        self.root.mkdir()
        self.tasks=[]
        self.scenes=[]
        self.sources={}
        self.matrix=[]
        self.auth={'usage':{},'decisions':{},'revoked':[]}
        self.add('DEMO1','runtime')

    def run_scan(self):
        return inspect(self.root,self.tasks,self.scenes,self.matrix,self.sources,self.auth,scope='demo')

    def row(self,n=0):
        return self.run_scan()[0]['rows'][n]

    def add(self,i,track,group=None):
        d=self.root/i
        d.mkdir()
        t=dict(a_id=i,case_id='example-'+i,track=track,isolation_group=group or i,
               source_sha256=fingerprint(i+'old'),reference_sha256=fingerprint(i+'ref'))
        self.tasks.append(t)
        self.sources[i]=dict(t,family='test-family',snapshot_batch='test-batch',fix_commits=[])
        ix=save(d,'index.json',t)
        u=dict(a_id=i,group=t['isolation_group'],state='unused',scope='demo',author='test-owner',
               evidence=save(d,'usage-proof',i),basis='illustrative laboratory log')
        self.auth['usage'][i]=dict(save(d,'usage.bulk.json',u),author=u['author'])
        roles=['target' if track=='runtime' else 'compile_target','legal_control','private_regression']
        local={i+'-'+r:dict(a_id=i,scenario_id=i+'-'+r,role=r) for r in roles}
        self.scenes.extend(local.values())
        identity=dict(t,scope='demo',scenarios=fingerprint(local),index=ix['sha256'])
        view=dict(isolated=True,redactions='masked external IDs',retrieval_policy='no network',
                  diagnostic=save(d,'diagnostic','sample input'),files={'src/lib.rs':save(d,'file','source')},
                  retrieval=[])
        patch=save(d,'changed','revised')
        paths={'src/lib.rs':patch}
        delta={'src/lib.rs':patch['sha256']}
        doc=dict(identity=identity,goal='maintain values',provenance='original',api_policy='preserve',
                 editable_paths=list(paths),visibility=view,change=paths,regression_value='observe sizes',
                 exceptions='no exceptions',profiles={})
        for k in ('witness','original_report','change_origin'):
            doc[k]=save(d,k,k)
        for cfg in ('debug','release'):
            env=dict(toolchain='sample',profile=cfg,target='isolated',mode='sample',features=[],
                     default_features=False,flags=[],seeds=[],repetitions=1)
            deps=save(d,cfg+'-dependency',cfg)
            base=dict(identity=identity,configuration=cfg,environment=fingerprint(env),graph=deps['sha256'],
                      change=fingerprint(delta))
            cal=dict(base,read_files=delta,read_trace=save(d,cfg+'-trace','trace '+cfg),
                     outcomes=dict(wrong_tree='reject',unchanged='reject',regression='reject',maintenance='accept'))
            profile=dict(environment=env,dependencies=deps,calibration=save(d,cfg+'-cal',cal),checks={})
            for sid,s in local.items():
                self.matrix.append(dict(a_id=i,scenario_id=sid,configuration=cfg))
                role=s['role']
                rule='verify '+role
                client=save(d,role,role)
                ref='expected_compile_rejection' if track=='compile' and role==roles[0] else 'normal'
                item=dict(rule=rule,client=client,allowed_reference=ref)
                for side,archive in [('old','source_sha256'),('reference','reference_sha256')]:
                    name=sid+'-'+cfg+'-'+side
                    result='compile_accepted' if track=='compile' else 'target_ub'
                    arm=dict(base,scenario_id=sid,side=side,role=role,archive=t[archive],client=client['sha256'],
                             contract=fingerprint(rule),verified=True,infrastructure_failure=False,
                             observed=result if side=='old' and role==roles[0] else ref,
                             evidence=save(d,name+'-evidence',name))
                    item[side]=save(d,name,arm)
                profile['checks'][sid]=item
            doc['profiles'][cfg]=profile
        save(d,'packet.bulk.json',doc)

    def sign(self,i='DEMO1',decision='admit',owner=None,members=None,whole=False,**extra):
        d=self.root/i
        result,evidence=self.run_scan()
        o=dict(a_id=i,scope='demo',seal=evidence[i]['seal'],decision=decision,signed_off=True,
               reviewer='test-reviewer',reason='isolated fixture')
        if whole:
            o['catalog_sha256']=result['catalog_sha256']
        if decision in ('admit','merge'):
            o.update(task_id=owner or i,members=members or [i],gates={k:'reason for '+k for k in SIX},
                     member_seals={j:evidence[j]['seal'] for j in (members or [i])},
                     objective_sha256=fingerprint(owner or i))
        o.update(extra)
        self.auth['decisions'][i]=dict(save(d,'decision.bulk.json',o),reviewer=o['reviewer'],independent=True)

    def mutate(self,change):
        d=self.root/'DEMO1'
        p=json.loads((d/'packet.bulk.json').read_bytes())
        change(p)
        save(d,'packet.bulk.json',p)

    def test_unsigned(self):
        r=self.row()
        self.assertTrue(r['ready'])
        self.assertFalse(r['signed'])
        self.assertEqual(self.run_scan()[0]['scores'],[])

    def test_tracks_and_partial(self):
        self.sign()
        for i,track in [('DEMO2','compile'),('DEMO3','runtime')]:
            self.add(i,track)
        self.assertEqual(self.run_scan()[0]['summary'],dict(ready=2,signed=1,runtime=1,compile=0,held=2))
        self.sign('DEMO2')
        self.assertEqual(self.run_scan()[0]['summary'],dict(ready=1,signed=2,runtime=1,compile=1,held=1))

    def test_compile_only(self):
        self.add('DEMO2','compile')
        self.sign('DEMO2')
        self.assertEqual(self.run_scan()[0]['independent']['tasks'],['DEMO2'])

    def test_hold_development_exclude(self):
        for n,d in enumerate(['hold','development','exclude'],1):
            i='DEMO'+str(n)
            if n!=1:
                self.add(i,'runtime')
            self.sign(i,d)
            self.assertTrue(self.row(n-1)['signed'])
            self.assertEqual(self.row(n-1)['decision'],d)
        self.assertEqual(self.run_scan()[0]['scores'],[])

    def test_merge_and_revocation(self):
        members=['DEMO1','DEMO2']
        self.add('DEMO2','runtime','DEMO1')
        self.sign(members=members)
        self.assertEqual(self.run_scan()[0]['scores'],[])
        self.sign('DEMO2','merge','DEMO1',members)
        self.assertEqual(self.run_scan()[0]['independent']['required_pairs'],12)
        self.assertEqual(self.row(1)['task_id'],'DEMO1')
        self.auth['revoked'].append(self.auth['decisions']['DEMO2']['sha256'])
        self.assertEqual(self.run_scan()[0]['scores'],[])

    def test_development_member(self):
        self.add('DEMO2','runtime','DEMO1')
        self.sign('DEMO2','development')
        self.sign()
        self.assertEqual(self.run_scan()[0]['scores'],[])

    def test_cross_track_merge(self):
        self.add('DEMO2','compile','DEMO1')
        members=['DEMO1','DEMO2']
        self.sign(members=members)
        self.sign('DEMO2','merge','DEMO1',members)
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_missing_signature(self):
        self.sign(signed_off=False)
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_no_implicit_trust(self):
        self.sign()
        self.auth['decisions'].clear()
        self.assertFalse(self.row()['signed'])
        self.auth['usage'].clear()
        self.assertFalse(self.row()['ready'])

    def test_unauthorized(self):
        self.sign()
        self.auth['decisions']['DEMO1']['independent']=False
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_changed_decision(self):
        self.sign()
        save(self.root/'DEMO1','decision.bulk.json',{})
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_whole_version_invalidated(self):
        self.sign(whole=True)
        self.add('DEMO2','compile')
        self.assertIn('obsolete_scope',self.row()['findings'])

    def test_packet_changed(self):
        self.sign()
        self.mutate(lambda p:p.update(goal='new goal'))
        self.assertFalse(self.row()['signed'])

    def test_drift_in_original(self):
        self.sign()
        save(self.root/'DEMO1','debug-trace','changed contents')
        self.assertFalse(self.row()['signed'])
        self.assertIn('invalid_technical_evidence',self.row()['findings'])

    def test_invalid_packet(self):
        for fn in [lambda p:p.update(reviewer='someone'),
                   lambda p:p['profiles'].pop('release'),
                   lambda p:p['profiles']['debug']['environment'].update(profile='release'),
                   lambda p:p['profiles']['debug']['checks']['DEMO1-target'].update(rule='exit 0'),
                   lambda p:p['profiles']['debug']['checks'].pop('DEMO1-private_regression'),
                   lambda p:p['profiles']['debug']['checks']['DEMO1-target'].update(
                      old=p['profiles']['debug']['checks']['DEMO1-target']['reference']),
                   lambda p:p.update(change={}),
                   lambda p:p['visibility'].update(isolated=False),
                   lambda p:p['visibility'].update(retrieval_policy='MRG-CRATES-')]:
            with self.subTest(fn=fn):
                path=self.root/'DEMO1/packet.bulk.json'
                original=path.read_bytes()
                self.mutate(fn)
                self.assertFalse(self.row()['technical'])
                path.write_bytes(original)

    def test_duplicated_raw_receipt(self):
        d=self.root/'DEMO1'
        def duplicate(doc):
            checks=doc['profiles']['debug']['checks']['DEMO1-target']
            orig=json.loads((d/checks['old']['file']).read_bytes())
            ref=json.loads((d/checks['reference']['file']).read_bytes())
            ref['evidence']=orig['evidence']
            checks['reference']=save(d,'modified',ref)
        self.mutate(duplicate)
        self.assertFalse(self.row()['technical'])

    def test_bad_joint_scope(self):
        self.sign(member_seals={})
        with self.assertRaises(ValueError):
            self.run_scan()

    def test_used(self):
        d=self.root/'DEMO1'
        doc=json.loads((d/'usage.bulk.json').read_bytes())
        doc['state']='used'
        self.auth['usage']['DEMO1'].update(save(d,'usage.bulk.json',doc))
        self.assertFalse(self.row()['ready'])

    def test_private_extension(self):
        self.sign()
        d=self.root/'DEMO1'
        s=dict(a_id='DEMO1',scenario_id='DEMO1-supp',origin='history',role='supplemental',
               basis=save(d,'basis','provenance'))
        save(d,'scenarios.bulk.json',[s])
        self.assertFalse(self.row()['signed'])

    def test_trust_boundaries(self):
        path=self.root.parent/'external.json'
        pin=save(path.parent,path.name,dict(self.auth,scope=SCOPE))['sha256']
        self.assertTrue(trust(path,pin,self.root))
        with self.assertRaises(ValueError):
            trust(path,'1'*64,self.root)
        with self.assertRaises(ValueError):
            trust(self.root/'bad',pin,self.root)

    def test_public_replay(self):
        tasks,scenes,_=baseline()
        self.assertEqual(rescan(scenes)['independent']['cases'],120)
        with self.assertRaises(ValueError):
            rescan(scenes[1:])
        with self.assertRaises(ValueError):
            rescan(scenes+[scenes[0]])
        with self.assertRaises(ValueError):
            rescan(scenes,[dict(t,track='other') for t in tasks])


if __name__=='__main__':
    unittest.main()
