"""Separate local credential presence, authority and signed state for the cut. Never sign or transmit."""
from register import *
from receipts import local_records
NAMES=['usage.bulk.json','handoff.mac.json','decision.bulk.json','record.json','decision.json',
       'usage.mac.json','decision.mac.json','packet.mac.json','packet.bulk.json','scenarios.bulk.json']
def inspect():
    r=baseline_report()
    prior=load(OUT/'P5.41/archive.json')['local_records']
    require(local_records()==prior,'new evidence inventory')
    files=Counter()
    heads={}
    for i in sorted(IDS):
        for scope,root in [('archive',STORE/'cases'),('active',RECORDS)]:
            for name in NAMES:
                path=root/i/name
                if not path.exists() and not path.is_symlink():continue
                heads[scope+'/'+i+'/'+name]=sha(original_bytes(path))
                files[name]+=1
    require(files=={'packet.bulk.json':4,'scenarios.bulk.json':2},'reassess new documents or withdrawn packets')
    prior_keys=keyed(r['rows'],ids=IDS)
    require(all(x['decision']=='hold' and not x['signed'] and not x['task_id'] and x['usage']=='unknown'
        and x['handoff']=='none' and not x['ready'] for x in r['rows']),'state change')
    details={k:len(list((CONTROL/k).rglob('receipt.json')))for k in ['benign','linked','direct-inputs']}
    obs=load(OUT/'P5.46/observations.csv')
    require(details['benign']==len({v['receipt']for v in obs})and details['direct-inputs']==sum(int(r['turns'])for r in load(OUT/'P5.43/direct-inputs.csv'))
        and details['linked']*2==len(load(OUT/'P5.44/locked-records.csv')),'new auxiliary material')
    return dict(files=dict(files),file_set=fingerprint(heads),input_scope=r['scope'],seals=fingerprint(
        {i:t['scope_sha256']for i,t in prior_keys.items()}),summary=r['summary'],gaps=r['gaps'],
        past_records=sum(prior['sets'].values()),historical_index=prior['index'],supplemental_receipts=details,
        technical=sorted(i for i,t in prior_keys.items() if t['technical']),applied_authority=r['authority_sha256'])
def render(data):
    require(data['input_scope']==SCOPE and data['seals']==load(PRIOR/'double-build.json')['seals']and
            data['summary']==load(V5/'independent.json')['summary'] and
            data['past_records']==771 and data['historical_index']==load(OUT/'P5.41/archive.json')['local_records']['index']
            and data['supplemental_receipts']=={'benign':40,'linked':98,'direct-inputs':12} and
            data['technical']==sorted(cohort(50)) and data['applied_authority']is None and
            data['files']=={'packet.bulk.json':4,'scenarios.bulk.json':2},'invalid initial cut')
    groups=[]
    for group in dict.fromkeys(BASE[i]['group']for i in PLAN):
        ids=GROUPS[group]['members'].split()
        proposed=min(state(i)for i in ids)
        groups.append(dict(group=group,members=' '.join(ids),first_batch=proposed,first_wave=proposed[:2]in ('50','51'),
            technical=' '.join(i for i in ids if i in data['technical']),usage='unknown',authority='not_provided',
            actual_handoff='none',effective_decisions=0,scope_set=fingerprint({i:DEC[i]['scope_sha256'] for i in ids})))
    first=[r for r in groups if r['first_wave']]
    require(len(groups)==109 and len(first)==13 and len(set().union(*(g['members'].split()for g in first)))==16,
            'group scope')
    counts=Counter()
    for s in SOURCES.values():counts[s['办理顺序']]+=int(s['原运行题数'])
    summary=dict(**blocked(49,IDS),technical=len(data['technical']),usage_unknown=len(groups),first_groups=len(first),
       first_members=sum(len(v['members'].split())for v in first),authenticated_usage=0,real_decisions=0,
       source_batches=len(SOURCES),runtime_cases_by_source=dict(counts),unchanged_seals=len(IDS))
    return {'inputs.json':encoded(data),'groups.csv':table(groups),'summary.json':encoded(summary)}
if __name__=='__main__':
    a=flags()
    save(49,render(inspect()if a.private else view(49,'inputs.json')),a.create)
    print(view(49,'summary.json'))
