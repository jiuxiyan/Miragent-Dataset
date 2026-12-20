"""Independent v1-candidate.3 inventory check from public facts. No runner or private data."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
E=HERE.parents[3]
EX='execution/'
ADM=EX+'admission/'
VERSION='v1-candidate.3'
OLDER=EX+'next/v1-candidate.2/'
CURRENT=ADM+VERSION+'/'
IDS={f'A-{i:03d}' for i in range(1,121)}
RT={'A-062','A-074'}
CT={'A-075','A-119'}
HIST={'A-007':1,'A-019':1,'A-029':1,'A-076':3}
REG={'A-092','A-100','A-110','A-112'}
PINS={
 'data/cases.jsonl':'c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1',
 'data/endpoints.csv':'3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33',
 EX+'p5/lineage/assignments.csv':'04810d45a2e508ab5954b2375d54951789ae0aabe492e22495c1284fc53b03bd',
 OLDER+'tasks.csv':'09c6eac26992d3ca6a289b436db4c4107d38e623ebd39c6ec888a15084bb69d6',
 OLDER+'scenarios.csv':'5e26a7fb008bc9c6835cf6c29463c1673741cd57d7e9e4e8941dbe5bcdc5285a',
 ADM+'scope/scenarios.csv':'826ebbfa6a4ebc3319a54400e9beb6eb8550c6bd640a067df3a48ddd860b3491'
}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(b):
    return sha256(b).hexdigest()


def signature(obj):
    return sha(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,
                          allow_nan=False).encode())


def unique(pairs):
    out=dict(pairs)
    need(len(pairs)==len(out),'repeated key')
    return out


def keyed(rows,key='a_id',keys=None):
    index=unique([(r[key],r) for r in rows])
    need(all(index) and (keys is None or set(index)==set(keys)),'identity set')
    return index


class Input:
    def __init__(self):
        self.hashes={}

    def raw(self,name):
        p=E/name
        need(p.resolve()==p and E in p.parents and p.is_file(),'invalid source '+name)
        b=p.read_bytes()
        d=sha(b)
        need(self.hashes.setdefault(name,d)==d==PINS.get(name,d),'source changed '+name)
        return b

    def table(self,name):
        rows=csv.DictReader(io.StringIO(self.raw(name).decode('utf-8-sig'),newline=''),strict=True)
        fields=rows.fieldnames
        need(fields and len(fields)==len(set(fields)) and all(fields),'bad columns '+name)
        out=list(rows)
        need(all(None not in r.keys() and None not in r.values() for r in out),'row width '+name)
        return out

    def js(self,name):
        b=self.raw(name)
        if name.endswith('.jsonl'):
            return [json.loads(line,object_pairs_hook=unique) for line in b.splitlines()]
        return json.loads(b,object_pairs_hook=unique)


def components(meta):
    """Connect original source keys and the additional corroborated release-manifest edge."""
    members={i:{i} for i in meta}
    first={}
    for i,r in meta.items():
        values=[(f,r[f]) for f in ('repository','source_sha256','crate')]
        for kind,key in values+[('fix',k) for k in r['fix_commits']]:
            if key:
                j=first.setdefault((kind,key),i)
                members[i].add(j)
                members[j].add(i)
    def groups():
        out={}
        for i in sorted(meta):
            todo=[i]
            while todo:
                n=todo.pop()
                if n not in out:
                    out[n]=i
                    todo.extend(members[n]-out.keys())
        return out
    old=groups()
    members['A-067'].add('A-118')
    members['A-118'].add('A-067')
    return old,groups()


def baseline(files):
    meta=keyed(files.js('data/cases.jsonl'),keys=IDS)
    ep=keyed(files.table('data/endpoints.csv'),keys=IDS)
    groups=keyed(files.table(EX+'p5/lineage/assignments.csv'),keys=IDS)
    pairs=files.table(EX+'p5/lineage/pairs.csv')
    extra=[p for p in pairs if p['linked_in_p4_rebuild']=='0' and p['isolation_link']=='1']
    need(len(extra)==1 and (extra[0]['left'],extra[0]['right'],extra[0]['same_package_repo'])==
         ('A-067','A-118','1'),'release group edge')
    tasks=keyed(files.table(OLDER+'tasks.csv'),keys=IDS)
    old,new=components(meta)
    need(len(set(old.values()))==110 and len(set(new.values()))==109,'partition size')
    for i,t in tasks.items():
        for k in ('a_id','case_id','crate','version','source_sha256','reference_endpoint'):
            need(t[k]==meta[i][k]==ep[i][k],i+' old identity')
        need(t['reference_sha256']==ep[i]['reference_sha256'] and
             t['track']==meta[i]['track']==groups[i]['track'],i+' track')
        need(meta[i]['split_group']==t['split_group']==old[i]==groups[i]['split_group'] and
             groups[i]['isolation_group']==new[i]==t['isolation_group'],i+' groups')
    return tasks,ep


def pilot_map(files):
    old=keyed(files.table(OLDER+'scenarios.csv'),'scenario_id')
    pilot=keyed(files.table(ADM+'scope/scenarios.csv'),'scenario_id')
    need(len(old)==73 and len(pilot)==24 and set(pilot)==
         {sid for sid,r in old.items() if r['a_id'] in RT|CT},'pilot scenarios')
    for sid,s in pilot.items():
        o=old[sid]
        need(all(o[k]==s[k] for k in ('a_id','scenario_id','role','evidence')) and
             s['configuration']==o['configurations'] and s['row_sha256']==signature(o),'pilot binding')
        name=s['evidence']
        rel='adjudication/controls.csv' if name=='../adjudication/controls.csv' else EX+name
        need(sha(files.raw(rel))==s['evidence_sha256'] and s['approved']=='no','approval or digest')
    need(Counter(x['role'] for x in pilot.values() if x['proposed_required']=='1')==
         {'target':4,'compile_target':3,'legal_control':4,'private_regression':4},'pilot proposals')
    return old


def check_endpoint(row,ep,reference,items,key):
    e=ep[row['a_id']]
    need(row['archive_sha256']==e['reference_sha256' if reference else 'source_sha256']
         and row['version']==e['reference_endpoint' if reference else 'version'],'endpoint binding')
    need(row['matched'] is True and [x['stage'] for x in items]==['metadata','check','miri']
         and all(type(x[key])==int and x[key]==0 for x in items),'normal record failed')


def maintenance(files,ep):
    rt=files.js(ADM+'runtime/receipts.json')
    need(rt['scope']=='release_maintenance_legal_only' and
         rt['admissions']==rt['method_patch_runs']==rt['target_runs']==0,'runtime scope')
    changes=keyed(rt['changes'],keys=RT)
    sets=defaultdict(list)
    for r in rt['rows']:
        i=r['a_id']
        c=changes[i]
        need(c['old_archive_sha256']==ep[i]['source_sha256'] and
             c['reference_archive_sha256']==ep[i]['reference_sha256'] and c['operations']>0,
             'runtime archive pair')
        check_endpoint(r,ep,r['arm']!='old',r['stages'],'exit_code')
        need(r['receipt_sha256']==signature({k:v for k,v in r.items() if k!='receipt_sha256'}),
             'runtime receipt')
        need(r['initial_tree_sha256']==c['result_tree_sha256' if r['arm']=='reference' else 'old_tree_sha256']
             and r['compiled_tree_sha256']==c['old_tree_sha256' if r['arm']=='old' else 'result_tree_sha256']
             and r['patch_sha256']==(c['patch_sha256'] if r['arm']=='maintenance' else None),
             'runtime tree transition')
        need(r['compiler_inputs']>0 and r['check_inputs_sha256']==r['miri_inputs_sha256'],'runtime actual inputs')
        sets[(i,r['profile'],r['scenario_id'])].append(r)
    need(set(sets)=={(i,profile,i+'-'+role) for i in RT for profile in ['dev','release']
                    for role in ['P1','P2']},'runtime scope inventory')
    for rows in sets.values():
        arms=keyed(rows,'arm',{'old','maintenance','reference'})
        need(all(arms['maintenance'][k]==arms['reference'][k] for k in
                 ['dependency_graph_sha256','compiled_tree_sha256','miri_inputs_sha256','stages'])
             and len({r['environment_sha256'] for r in rows})==len({r['client_sha256'] for r in rows})==1,
             'runtime reconstructed')
    trials=files.js(ADM+'compile/bindings.json')
    need(len(trials)==2,'compile repeat')
    fingerprints=[]
    for trial in trials:
        need(trial['scope']=='release_transition_only' and trial['approvals']==trial['model_patch_runs']==
             trial['target_runs']==0 and trial['features_as_p52'] is True,'compile scope')
        arm_codes={}
        for r in trial['rows']:
            i=r['a_id']
            c=trial['changes'][i]
            ref=r['arm']=='reconstructed'
            check_endpoint(r,ep,ref,r['phases'],'exit')
            need(r['binding_sha256']==signature({k:v for k,v in r.items() if k not in ('binding_sha256','phases')})
                 and r['source_tree_sha256']==c['after' if ref else 'before']
                 and r['change_sha256']==c['change_sha256'] and c['changed_compiler_inputs']>0,'compile tree')
            code=(i,r['arm'],r['scenario_id'])
            need(code not in arm_codes,'duplicate compile arm')
            arm_codes[code]=r['binding_sha256']
        need(set(arm_codes)=={(i,a,f"{i}-P52-{n:02d}") for i in CT for a in ['old','reconstructed']
                              for n in (1,2)},'compile arms')
        fingerprints.append(arm_codes)
    need(fingerprints[0]==fingerprints[1],'compile repeat')
    return dict(runtime_observations=len(rt['rows']),compile_observations=len(trials[0]['rows']),
                runtime_transition_rows=len(sets),compile_transition_rows=len(fingerprints[0])//2,
                new_target_runs=0,model_patch_runs=0,admissions=0)


def additions(files,ep,old):
    scenes=dict(old)
    hist=ADM+'extension/behavior/'
    reg=ADM+'extension/coverage/'
    records=keyed(files.table(hist+'history.csv'),'scenario_id')
    need(Counter(x['a_id'] for x in records.values())==HIST,'target history coverage')
    historical=keyed(files.table(hist+'new_scenarios.csv'),'scenario_id',records)
    for sid,r in historical.items():
        i=r['a_id']
        obs=records[sid]
        need(i==obs['a_id'] and sid not in scenes and sid.startswith(i+'-H59-') and
             r['role']=='target' and r['configurations']==obs['profiles'] and
             r['evidence']=='history.csv' and obs['origin']=='archived_only'
             and obs['decision']=='hold' and obs['scoring']=='no','historical role')
        need(obs['old_target_observations']=='2' and
             int(obs['reference_normal'])==int(obs['reference_runtime_executions'])==2*(i=='A-007') and
             int(obs['reference_compile_reject'])=={'A-007':0,'A-019':2,'A-029':1,'A-076':1}[i],
             'archived observations')
        flag='normal' if i=='A-007' else 'compile_rejection'
        outcome='archived old_runtime_flag / reference_'+flag
        if sid=='A-076-H59-01':outcome+='; one old process record incomplete'
        need(r['observations']==outcome and int(obs['old_missing_process_metadata'])==
             (sid=='A-076-H59-01'),'archive limitation lost')
        scenes[sid]=dict(r,origin='p59_history',evidence='admission/extension/behavior/history.csv',
                         scoring='no',task_id='')
    summary=files.js(reg+'receipts.json')
    need(summary['approved'] is False and summary['target_runs']==0 and
         summary['role']=='private_regression' and summary['offline'] is True,'private scope')
    controls=keyed(files.table(reg+'new_scenarios.csv'),keys=REG)
    observed=defaultdict(list)
    repeats=[]
    for r in summary['rows']:
        i=r['a_id']
        need(i in REG and r['case_id']==ep[i]['case_id'] and
             r['scenario_id']==controls[i]['scenario_id']==i+'-P59-R','regression identity')
        check_endpoint(r,ep,r['side']=='reference',r['phases'],'exit_code')
        need(len(r['runs'])==2,'regression repeat')
        repeats.extend(run['sha256'] for run in r['runs'])
        observed[i].append(r)
    need(len(set(repeats))==len(repeats)==16 and
         all(re.fullmatch('[0-9a-f]{64}',h) for h in repeats),'repeated or invalid evidence')
    for i,r in controls.items():
        arms=keyed(observed[i],'side',{'old','reference'})
        sid=r['scenario_id']
        need(sid not in scenes and r['role']==summary['role'] and r['configurations']==summary['profile']
             and r['observations']=='matched' and r['evidence']=='receipts.json'
             and arms['old']['control_sha256']==arms['reference']['control_sha256'],'client comparison')
        scenes[sid]=dict(r,origin='p59_regression',evidence='admission/extension/coverage/receipts.json',
                         scoring='no',task_id='')
    need(len(scenes)==83 and len({r['a_id'] for r in scenes.values()})==26,
         'logical count or unexpected new identities')
    return scenes,dict(archived_scenarios=len(records),archived_old_observations=12,
                       incomplete_old_process_records=1,
                       private_regressions=len(controls),private_first_endpoints=len(summary['rows']),
                       private_repeat_endpoints=len(summary['rows']),target_executions=0)


def comparisons(previous,expected,tasks,scenes,held,gates):
    old_keys=set(next(iter(previous.values())))-{'known_scenarios'}
    counts=Counter(r['a_id'] for r in expected.values())
    need(set(previous)==set(tasks)==set(held)==set(gates)==IDS,'disposition IDs')
    need(set(scenes)==set(expected),'logical IDs')
    for sid,want in expected.items():
        row=scenes[sid]
        need(all(row[k]==v for k,v in want.items()) and row['scoring']=='no' and row['task_id']=='',
             'scenario changed '+sid)
    for i,r in tasks.items():
        need(all(r[k]==previous[i][k] for k in old_keys),i+' identity or status changed')
        need(r['known_scenarios']==str(counts[i]) and r['decision']=='hold' and r['target_replay']=='not_run'
             and not r['task_id'] and not r['review_digest'],i+' incorrect task')
        h=held[i];g=gates[i]
        need(h['reason'].strip() and h['next_step'].strip() and h['status']==r['status'] and
             h['track']==r['track'],i+' hold missing')
        need(g['decision']=='hold' and g['signoff']=='none' and all(g[k].strip() for k in
             ('g1_scope','g2_visibility','g3_pair','g4_behavior','g5_binding','g6_approval')),
             i+' unsupported approval or missing technical evidence')
    met=Counter(r['status'] for r in tasks.values())
    need(met=={'待复核':70,'阻塞':50},'status distribution')
    track=Counter(r['track'] for r in tasks.values())
    need(track=={'runtime':116,'compile':4},'track distribution')
    return dict(cases=len(tasks),tracks=track,status=met,decisions=Counter(t['decision'] for t in tasks.values()),
                isolation_groups=len({r['isolation_group'] for r in tasks.values()}),
                historical_groups=len({r['split_group'] for r in tasks.values()}),
                identified_scenarios=len(scenes),cases_with_identified_scenarios=len(counts),
                with_public_pair=sum(r['has_legal_pair']=='1' for r in tasks.values()),
                roles=Counter(s['role'] for s in scenes.values()))


def no_freeze(summary,counts,previous):
    for k in ('cases','status','isolation_groups','historical_groups','identified_scenarios',
              'cases_with_identified_scenarios'):
        need(summary[k]==counts[k],k+' mismatch')
    need(summary['version']==VERSION and summary['new_scenarios']==counts['identified_scenarios']-previous and
         summary['scored_by_track']=={'runtime':0,'compile':0} and summary['formal_review_records']==0 and
         summary['scored_tasks']==summary['target_replays']==0 and summary['official_denominator'] is None and
         summary['frozen'] is False and summary['with_legal_pair']['cases']==counts['with_public_pair']==23,
         'unexpected freeze or approval')
    need(summary.get('repair_rate') is None,'invalid rate')


def audit(files):
    original,ep=baseline(files)
    prior=pilot_map(files)
    upkeep=maintenance(files,ep)
    expected,extra=additions(files,ep,prior)
    ledger=files.js(ADM+'release/review-ledger.json')
    need(ledger['version']==VERSION and ledger['indexed_cases']==120 and ledger['records']==[] and
         not ledger.get('unsigned',[]),'new decisions require a separate review')
    for tab in ('scored.csv','excluded.csv'):
        need(files.table(CURRENT+tab)==[],tab+' not empty')
    tasks=keyed(files.table(CURRENT+'tasks.csv'),keys=IDS)
    scenes=keyed(files.table(CURRENT+'scenarios.csv'),'scenario_id')
    held=keyed(files.table(CURRENT+'held.csv'),keys=IDS)
    gates=keyed(files.table(CURRENT+'gates.csv'),keys=IDS)
    counts=comparisons(original,expected,tasks,scenes,held,gates)
    summary=files.js(CURRENT+'summary.json')
    no_freeze(summary,counts,len(prior))
    return dict(verification='passed',version=VERSION,scope='public_evidence_snapshot',
                counts=counts,pilot_scenarios=24,proposed_required=15,maintenance=upkeep,
                additions=extra,scored_by_track={'runtime':0,'compile':0},excluded=0,
                frozen=False,official_denominator=None,sha256=files.hashes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true',help='create a new independent receipt once')
    args=p.parse_args()
    result=audit(Input())
    raw=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    output=HERE/'receipt.json'
    need(not output.is_symlink(),'receipt cannot be an indirect path')
    if args.create:
        with output.open('xb') as f:f.write(raw)
    if output.exists():
        need(output.read_bytes()==raw,'snapshot drift')
    print('Independent check: 120 IDs, 109 groups, 83 scenarios, 0 scoring tasks; freeze withheld.')


if __name__=='__main__':
    main()
