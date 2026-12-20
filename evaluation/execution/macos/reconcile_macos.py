"""P5.37. Reconstruct the unsigned cut independently, then compare against both admission and release."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re

from catalog import (EV,EX,HERE,IDS,PRIVATE,SCOPE,STORE,V4,compare,encoded,fingerprint,
                     keyed,load,queue,require,sha,table)

OUT=HERE/'reconciliation'
B=HERE/'batches'
EXPECTED={'A-075','A-078','A-082','A-119'}
ROLES={'compile_target','legal_control','private_regression'}
HASH=re.compile('[0-9a-f]{64}')


def reference(root,ref):
    name=Path(ref['file'])
    require(not name.is_absolute() and '..' not in name.parts and name.parts[0]=='blobs','not a local blob')
    f=root/name
    require(f.resolve()==f and f.stat().st_nlink==1 and sha(f.read_bytes())==ref['sha256'],'evidence changed')
    return f.read_bytes()


def packets():
    from intake import scan
    from release import validate
    from pilot import inspect_case
    import library
    # The controlled packet checks re-open compiler logs and inputs. They cannot issue any decision.
    for i in ('A-119','A-075'):inspect_case(i)
    for i in ('A-078','A-082'):library.check_packet(library.evidence(i=='A-082'),i)
    cases=load(V4/'tasks.csv')
    versions=keyed(cases)
    groups=defaultdict(list)
    local=defaultdict(dict)
    for row in cases:groups[row['isolation_group']].append(row['a_id'])
    for row in load(V4/'scenarios.csv'):
        local[row['a_id']][row['scenario_id']]=row
    items=[]
    all_blobs={}
    seed={}
    packet_ids=set()
    added=[]
    for i in sorted(versions):
        t=versions[i]
        root=PRIVATE/'cases'/i
        idx=root/'index.json'
        entry=STORE/'cases'/i/'index.json'
        require(idx.resolve()==idx and sha(idx.read_bytes())==sha(entry.read_bytes()),'historical index drift')
        # This is the evidence cutoff. A later delivery or signature requires a new cut.
        files={p.name for p in root.iterdir()}
        require(files<={'index.json','packet.bulk.json','scenarios.bulk.json','blobs'} and
                all(p.name=='index.json' for p in entry.parent.glob('*.json')),'new review evidence '+i)
        if 'scenarios.bulk.json' in files:
            for x in load(root/'scenarios.bulk.json'):
                sid=x['scenario_id']
                require(x['a_id']==i and sid not in local[i] and x['role'] in ROLES-{'compile_target'}
                        and sid.startswith(i+'-') and reference(root,x['basis']),'bad extension')
                local[i][sid]=x
                added.append(dict(a_id=i,scenario_id=sid,role=x['role'],source='macOS',scored=False,
                                  basis_sha256=x['basis']['sha256']))
        identity={k:t[k] for k in ['a_id','case_id','source_sha256','reference_sha256','track','isolation_group']}
        identity.update(scope=SCOPE,index=sha(idx.read_bytes()),scenarios=fingerprint(local[i]))
        signed_part=''
        checks=[]
        if 'packet.bulk.json' in files:
            packet_ids.add(i)
            packet=load(root/'packet.bulk.json')
            require(packet['identity']==identity and t['track']=='compile','unexpected packet scope')
            signed_part=fingerprint(packet)
            profile=packet['profiles']['baseline']
            require(set(profile['checks'])==set(local[i]) and {r['role'] for r in local[i].values()}==ROLES,'incomplete role coverage')
            require(not {'signature','reviewer','gates','decision','signed_off'}&set(packet),'unexpected approval')
            for sid,c in profile['checks'].items():
                checks.append([sid,'baseline'])
                require(reference(root,c['client']),'empty client')
                for side in ('old','reference'):
                    arm=json.loads(reference(root,c[side]))
                    provenance=arm['evidence']
                    require(arm['identity']==identity and arm['scenario_id']==sid and arm['side']==side and
                            arm['role']==local[i][sid]['role'] and arm['client']==c['client']['sha256'] and
                            arm['archive']==t['source_sha256' if side=='old' else 'reference_sha256'] and
                            arm['verified'] and not arm['infrastructure_failure'],'misbound observation')
                    data=json.loads(reference(root,provenance))
                    require(len(data['rows'])==3 and provenance['sha256'] not in all_blobs,'reuse across arms or cases')
                    all_blobs[provenance['sha256']]=(i,sid,side)
        group=groups[t['isolation_group']]
        unknown={j:dict(state='unknown',author='',digest='') for j in group}
        scope=fingerprint([identity,signed_part,unknown])
        seed[i]=dict(technical=bool(signed_part),scope_sha256=scope,pairs=sorted(checks))
        items.append(dict(a_id=i,track=t['track'],group=t['isolation_group'],historical_index=identity['index'],
                          technical=bool(signed_part),scope_sha256=scope,required_pairs=len(checks),
                          usage='unknown',signed=False,decision='hold',handoff='none',scored=False))
    require(packet_ids==EXPECTED and len(all_blobs)==30,'technical package set changed')
    independent_catalog=fingerprint([list(versions.values()),local,load(EX/'admission/review/configurations.csv')])
    actual=scan()
    audit=validate(actual)
    require(independent_catalog==actual['catalog_sha256'] and not actual['scores'] and
            actual['authority_sha256'] is None and actual['independent']['scenarios']==sum(map(len,local.values())),
            'catalog or authority drift')
    for i,r in audit.items():
        require(r['technical']==seed[i]['technical'] and r['scope_sha256']==seed[i]['scope_sha256'] and
                sorted(r['required'])==seed[i]['pairs'] and r['usage']=='unknown' and not r['signed'] and
                not r['ready'] and r['decision']=='hold' and not r['task_id'] and r['handoff']=='none',
                'independent scope mismatch '+i)
    info=dict(catalog_sha256=independent_catalog,scope=SCOPE,scenarios=sum(map(len,local.values())),
              required_technical_pairs=sum(len(x['pairs']) for x in seed.values()),
              unique_arm_records=len(all_blobs),declarations=0,handoffs=0,authenticated_decisions=0,
              authorized=0,revocations_received=0,score_sha256=fingerprint([]),dispositions_sha256=
              fingerprint([[i,'hold',False,''] for i in sorted(seed)]))
    require(all(actual['independent'][k]==info[k] for k in ('score_sha256','dispositions_sha256')),'score drift')
    return items,added,info


def records(rows,extra):
    # Recount the repeated controls directly, without relying on phase summaries.
    main=[]
    for folder in sorted(B.glob('P5.*')):
        if not (folder/'observations.csv').is_file():continue
        specs=load(folder/'scope.json')
        data=load(folder/'observations.csv')
        for i,runids in specs['checks'].items():
            entries=[r for r in data if r['a_id']==i]
            require(len(entries)==8 and len(set(runids))==2 and
                    {(r['run'],r['side'],r['role']) for r in entries}==
                    {(a,b,c) for a in runids for b in ('old','reference') for c in ('public','private')},
                    'missing role or arm '+i)
            digests=set()
            for role in ['public','private']:
                part=[r for r in entries if r['role']==role]
                clients={r['client_sha256'] for r in part}
                require(len(clients)==1 and all(HASH.fullmatch(x) for x in clients),'changed client '+i)
                digests.update(clients)
                successful=all(r['metadata']==r['compile']==r['miri']=='pass' for r in part)
                stable=len({r['stdout_sha256'] for r in part})==1
                require((successful and stable)==(rows[i]['new_primary_'+role]=='matched'),'normal verdict '+i)
            require(len(digests)==2,'identical clients')
        main.extend(data)
    prior=[r for p in B.glob('P5.*/prior.csv') for r in load(p)]
    compat=[r for p in B.glob('P5.*/compatibility.csv') for r in load(p)]
    keys=lambda seq:{(x['a_id'],x['run'],x['side'],x['role']) for x in seq}
    require(len(keys(main+prior+compat))==len(main+prior+compat),'double counted observation')
    unique={r['a_id'] for r in main}
    both=[i for i in unique if rows[i]['new_primary_public']==rows[i]['new_primary_private']=='matched']
    require(len(main)==len(unique)*8 and len(unique)==102 and len(both)==86,'repeated profile cutoff')
    pilot=load(HERE/'pilot/contracts.csv')
    later=[r for phase,i in [('P5.34','A-078'),('P5.36','A-082')]
           for r in load(B/phase/'contracts.csv') if r['a_id']==i]
    require(len(keyed(pilot,'scenario_id'))==7 and len(later)==24,'missing technical check')
    arms=Counter()
    for r in pilot:
        require(r['agreement']=='yes' and r['old_lock_preserved']=='yes','pilot drift')
        for k in ('old','reference','source_only'):
            arms[r['scenario_id'],'maintenance' if k=='source_only' else k]+=int(r[k])
    for r in later:
        require(r['outcome']=='matched','contract drift')
        arms[r['scenario_id'],r['arm']]+=int(r['repetitions'])
    scenarios=keyed(load(V4/'scenarios.csv')+extra,'scenario_id')
    expected={sid for sid,r in scenarios.items() if r['a_id'] in EXPECTED}
    require(arms==Counter({(sid,k):3 for sid in expected for k in ('old','reference','maintenance')}),
            'unverified contract or duplicate check')
    types=sum(n for (sid,k),n in arms.items() if scenarios[sid]['role']=='compile_target')
    return dict(primary_ids=len(unique),matched_primary_both=len(both),primary_rows=len(main),
                primary=Counter(r['miri'] for r in main),prior_rows=len(prior),prior=Counter(r['miri'] for r in prior),
                compatibility=Counter(r['miri'] for r in compat),required_technical_checks=len(expected),
                library_only=types,legal_miri=sum(arms.values())-types,three_arm_total=sum(arms.values()))


def assemble(items,extra,audit):
    index=keyed(items,ids=IDS)
    roster=keyed(V4/'tasks.csv',ids=IDS)
    review=keyed(B/'P5.36/revisit.csv',ids=IDS)
    q=queue()
    groups=keyed(EX/'P5-MACOS-GROUPS.csv','isolation_group')
    require(len(groups)==109 and Counter(i for v in groups.values() for i in v['members'].split())==Counter(IDS),
            'overlapping or missing group')
    previous=load(V4/'scored.csv')
    require(not previous,'previous formal cut differs')
    technical=set()
    missing=set()
    for i,x in index.items():
        r=review[i]
        require(x['group']==r['group']==q[i]['isolation_group']==roster[i]['isolation_group'] and
                i in groups[x['group']]['members'].split() and x['track']==r['track']==roster[i]['track']
                and x['scope_sha256']==r['scope_sha256'] and str(x['technical'])==r['technical'] and
                str(x['signed'])==str(x['scored'])=='False' and x['usage']=='unknown' and x['handoff']=='none'
                and x['decision']=='hold' and HASH.fullmatch(x['historical_index']),'recount differs '+i)
        if r['technical']=='True':technical.add(i)
        if r['original_entry']=='missing':missing.add(i)
    require(technical==EXPECTED and missing==set(keyed(EX/'bulk/q7/missing.csv')),'scope mismatch')
    require({(r['a_id'],r['role']) for r in extra}=={(i,k) for i in ('A-078','A-082')
            for k in ('legal_control','private_regression')} and len(extra)==4,'unaccounted extension')
    require(all(audit[k]==0 for k in ('declarations','handoffs','authenticated_decisions','authorized')) and
            audit['scenarios']==len(load(V4/'scenarios.csv'))+len(extra) and audit['score_sha256']==fingerprint([])
            and audit['dispositions_sha256']==fingerprint([[i,'hold',False,''] for i in sorted(index)]),
            'publication status drift')
    buckets=[]
    def describe(key,name,members):
        s=set(members)
        require(len(s)==len(members) and bool(s),'duplicate membership')
        buckets.append(dict(dimension=key,level=name,cases=len(s),
                    runtime=sum(q[i]['track']=='runtime' for i in s),compile=sum(q[i]['track']=='compile' for i in s),
                    historical_blocked=sum(q[i]['v4_status']=='阻塞' for i in s),missing_original=len(missing&s),
                    unregistered=sum(review[i]['prior_cohort']=='unregistered' for i in s),technical=len(technical&s),
                    technical_ids=' '.join(sorted(technical&s)),unresolved_group_use=len({review[i]['group'] for i in s}),
                    handoffs=0,authorized=0,frozen=0))
    for dimension,column in [('track','track'),('history','v4'),('evidence','prior_cohort'),('family','family'),
                             ('source_batch','source_batch'),('priority','usage_wave'),('phase','phase'),
                             ('batch','batch'),('first_issue','primary_issue')]:
        part=defaultdict(list)
        for i,r in review.items():part[r[column]].append(i)
        for k,v in sorted(part.items()):describe(dimension,k,v)
        require(sum(x['cases'] for x in buckets if x['dimension']==dimension)==120,'missing breakdown')
    for dim,n in [('batch',29),('source_batch',48),('family',7),('phase',9),('evidence',5)]:
        require(sum(x['dimension']==dim for x in buckets)==n,'wrong dimension '+dim)
    affected={review[i]['group'] for i in technical}
    demand=[]
    for g,y in groups.items():
        members=y['members'].split()
        focus=technical.intersection(members)
        demand.append(dict(group=g,priority=y['usage_wave'],members=y['members'],tracks=y['tracks'],
                   technical=' '.join(sorted(focus)),technical_count=len(focus),
                   other_members=' '.join(sorted(set(members)-focus)),usage='unknown',role='研究与方法负责人',
                   review_status='未交接',authority='未核实',next_step='核用途证明、版本、例外和独立资格，再决定交接范围'
                   if focus else '核整组用途并按逐题缺件表补充技术材料'))
    require(len(affected)==4 and sum(len(groups[g]['members'].split()) for g in affected)==6,'wrong group dependency')
    counts=Counter(v['prior_cohort'] for v in review.values())
    blocked=sum(r['v4']=='阻塞' for r in review.values())
    runtime=sum(r['track']=='runtime' for r in review.values())
    no_target=sum(int(not int(r['v4_registered_targets'])) for r in q.values())
    constraints=[]
    for goal in [110,114,120]:
        lower=lambda size:max(0,goal-(len(index)-size))
        constraints.append(dict(goal=goal,actual_gap=goal,maximum_unscored=len(index)-goal,
                        minimum_runtime=lower(runtime),minimum_originally_blocked=lower(blocked),
                        minimum_without_historical_target=lower(no_target),minimum_unregistered=lower(counts['unregistered']),
                        minimum_missing_originals_to_restore=lower(len(missing)),
                        ceiling_six_absent=len(index)-len(missing),gap_if_one_more_lost=max(0,goal-(len(index)-len(missing)-1))))
    observed=records(review,extra)
    require(observed['required_technical_checks']==audit['required_technical_pairs']==sum(int(x['required_pairs'])
            for x in index.values()),'pair totals disagree')
    overview=dict(original=len(index),groups=len(groups),source_batches=len({r['source_batch'] for r in review.values()}),
                  families=len({r['family'] for r in review.values()}),cohorts=counts,technical=sorted(technical),
                  technical_pending_usage=len(technical),incomplete=len(index)-len(technical),
                  ready=0,handoffs=0,approved=0,newly_frozen=0,removed=0,net=0,active_frozen=0,
                  missing_originals=sorted(missing),if_unrecovered=len(index)-len(missing),optimistic_max=len(index),
                  first_groups=sorted(affected),first_group_members=sorted(i for g in affected for i in groups[g]['members'].split()),
                  formal_denominator=None,repair_rate=None,observations=observed,unresolved_use=len(groups),
                  unsigned_holds=len(index),gap_114=114,gap_120=120)
    return {OUT/'roster.csv':table(items),OUT/'extensions.csv':table(extra),OUT/'cut.json':encoded(audit),
            OUT/'distribution.csv':table(buckets),OUT/'groups.csv':table(demand),OUT/'bounds.csv':table(constraints),
            OUT/'summary.json':encoded(overview)}


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--private',action='store_true')
    arg.add_argument('--create',action='store_true')
    opt=arg.parse_args()
    require(opt.private or not opt.create,'controlled input required')
    args=packets() if opt.private else (load(OUT/'roster.csv'),load(OUT/'extensions.csv'),load(OUT/'cut.json'))
    compare(assemble(*args),opt.create)
    print('Independent reconciliation of original IDs, usage groups, required pairs and dispositions passed.')
