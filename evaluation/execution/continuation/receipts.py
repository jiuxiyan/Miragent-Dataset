"""Reconcile original evidence identifiers with the pinned profile. This code does not launch any projects."""
from core import *
import argparse, json
from catalog import HOST

def classify(b,env,profile):
    flags=set()
    if HOST.encode() in b:
        flags.add('host_mention')
        try:doc=json.loads(b)
        except (ValueError,UnicodeError):doc=None
        if isinstance(doc,dict) and {'resolve','packages','workspace_members','workspace_root'}<=set(doc):
            flags.add('cargo_metadata')
    if b'host: '+HOST.encode() in b:flags.add('explicit_host')
    if b'x86_64-unknown-linux' in b:flags.add('linux_mention')
    if profile.encode() in b:flags.add('profile_digest')
    if env['binaries']['rustc'].encode() in b:flags.add('rustc_digest')
    commit=next(s.split(' ',1)[1] for s in env['rustc'] if s.startswith('commit-hash: '))
    if commit[:9].encode() in b:flags.add('rustc_revision')
    if SCOPE.encode() in b:flags.add('scope_id')
    if all(w in b for w in [b'"configuration"',b'"scenario_id"',b'"environment"',b'"observed"',b'"infrastructure_failure"']):
        flags.add('receipt_shape')
    return flags

def local_records():
    reviewed={}
    root=PRIVATE
    local=Counter()
    for key,folder in [('normal','normal'),('original_project','direct'),('supplement','secondary')]:
        for f in sorted((root/folder).rglob('receipt.json' if folder=='secondary' else 'result.json')):
            obj=load(f)
            require(obj['a_id'] in IDS and set(obj.get('attempts',obj.get('results',{})))=={'private','public'},
                    'additional role needs review')
            local[key]+=1
            reviewed[f.relative_to(STORE).as_posix()]=sha(f.read_bytes())
    for folder in ['type-checks','library-checks']:
        for f in sorted((root/folder).rglob('receipt.json')):
            obj=load(f)
            require(obj['a_id'] in members(40),'additional project receipt requires review')
            local['compile_cases']+=1
            reviewed[f.relative_to(STORE).as_posix()]=sha(f.read_bytes())
    for d in [STORE/'p52-runtime',STORE/'p57-runtime',PRIVATE/'runtime-1',PRIVATE/'runtime-2']:
        for f in sorted(d.rglob('normal*.json' if d.name=='p52-runtime' else 'redacted.json')):
            r=load(f)
            require(r['target_runs']==0,'new target data requires independent verification')
            local['pilot_reports']+=1
            reviewed[f.relative_to(STORE).as_posix()]=sha(f.read_bytes())
    require(local['pilot_reports']==6 and local['normal']>=408 and local['original_project']>=142,'missing local results')
    return dict(sets=dict(local),index=fingerprint(reviewed),runtime_target_reports=0)

def historical():
    env=load(MAC/'environment.json')
    platform=load(MAC/'baseline.json')['environment']
    require(fingerprint(env)==platform,'unexpected platform')
    refs=defaultdict(set)
    role=defaultdict(lambda:defaultdict(set))
    for i in sorted(IDS):
        for item in original(i)['members']:
            h=item['sha256']
            if h==EMPTY:continue
            refs[h].add(i)
            for v in item['roles']:role[i][v].add(h)
    seen=set()
    tagged=defaultdict(set)
    samples=defaultdict(lambda:defaultdict(set))
    for f in sorted((STORE/'objects').glob('*/*')):
        h=f.name
        require(f.parent.name==h[:2] and h not in seen,'duplicate or misplaced object')
        b=blob(h)
        seen.add(h)
        for flag in classify(b,env,platform):
            tagged[flag].add(h)
            for i in refs.get(h,()):samples[i][flag].add(h)
    require(len(seen)==8762 and set(refs)<=seen,'archive object mismatch')
    require(tagged['host_mention']==tagged['cargo_metadata'] and
            not any(tagged[k] for k in ['profile_digest','explicit_host','rustc_revision','rustc_digest','receipt_shape','scope_id']),
            'additional host evidence requires separate assessment')
    rows=[]
    for i,r in ROSTER.items():
        if r['track']!='runtime':continue
        samples_i=samples[i]
        rows.append(dict(a_id=i,source_batch=r['source_batch'],stage=r['phase'],
            original_entries=len(role[i]['harness_entry']),receipts=len(role[i]['audit_or_receipt']),
            logs=len(role[i]['raw_run_log']),reference_material=len(role[i]['fixed_arm_raw_evidence']),
            env_objects=len(role[i]['environment']),linux_mentions=len(samples_i['linux_mention']),
            mac_mentions=len(samples_i['host_mention']),mac_metadata=len(samples_i['cargo_metadata']),
            profile_hits=len(samples_i['profile_digest']),pinned_target_pair='missing',
            recovery='核授权评测端的同配置两端原始回执' if role[i]['harness_entry'] else '先恢复本编号的非空原件'))
    inventory=dict(storage=len(seen),nonempty_indexed=len(refs),unassigned_or_empty=len(seen-set(refs)),
        store_digest=fingerprint(sorted(seen)),profile=platform,by_marker={k:len(h) for k,h in tagged.items()},
        host_mention_cases=sorted(i for i,s in samples.items() if s.get('host_mention')),
        local_records=local_records())
    return rows,inventory

def rollup(rows,inventory):
    byid=keyed(rows,ids=[i for i,r in ROSTER.items() if r['track']=='runtime'])
    batches=[]
    for batch in sorted(set(r['source_batch'] for r in rows)):
        part=[r for r in rows if r['source_batch']==batch]
        batches.append(dict(batch=batch,ids=' '.join(r['a_id'] for r in part),runtime=len(part),
            with_log=sum(int(r['logs'])>0 for r in part),with_reference_material=sum(int(r['reference_material'])>0 for r in part),
            with_mac_mention=sum(int(r['mac_mentions'])>0 for r in part),with_profile=sum(int(r['profile_hits'])>0 for r in part),
            no_entry=sum(int(r['original_entries'])==0 for r in part),receipts_needed=sum(r['pinned_target_pair']=='missing' for r in part)))
    require(len(batches)==48 and sum(r['runtime'] for r in batches)==116,'source batch omission')
    require(all(ROSTER[i]['source_batch']==r['source_batch'] and r['mac_metadata']==r['mac_mentions'] and
        r['pinned_target_pair']=='missing' and int(r['profile_hits'])==0 for i,r in byid.items()),'profile evidence changed')
    require({r['a_id']for r in rows if not int(r['original_entries'])}==set(members(47)), 'original entry count changed')
    require(inventory['storage']==8762 and inventory['profile']==fingerprint(load(MAC/'environment.json')) and
            inventory['by_marker']['profile_digest']==0 and
            inventory['by_marker']['host_mention']==inventory['by_marker']['cargo_metadata'],'source summary drift')
    return {'runtime.csv':table(rows),'archive.json':encoded(inventory),'sources.csv':table(batches)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'originals required')
    base=OUT/'P5.41'
    rows,inventory=historical() if a.private else (load(base/'runtime.csv'),load(base/'archive.json'))
    output(41,rollup(rows,inventory),a.create)
    print(inventory)
