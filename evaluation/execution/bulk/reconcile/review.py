"""P5.23. Recompute this unsigned cutoff from the public records and compare the private scan on request."""
from pathlib import Path
import sys
import argparse
from collections import Counter, defaultdict

R=Path(__file__).resolve().parent
B=R.parent
sys.path[:0]=[str(B),str(B/'intake')]
from ledger import EX, V3, PHASE, start, build
from common import IDS, load, keyed, require, table, encoded, compare, fingerprint
from interim import additions, current
from check import rescan, PRIVATE
from independent.verify import verify

TRACKS=('runtime','compile')
DATE='2026-12-15'
LATE='B20261125-248'


def acquire(private=False):
    queue,groups,usage=start()
    old=keyed(V3/'tasks.csv',ids=IDS)
    history,disputes=additions()
    scenes=load(V3/'scenarios.csv')+history
    keyed(scenes,'scenario_id')
    counts=Counter(s['a_id'] for s in scenes)
    tasks=[dict(t,known_scenarios=str(counts[i]),status='阻塞' if i in disputes else t['status'])
           for i,t in old.items()]
    report=rescan(scenes,tasks)
    if private:
        require(report==rescan(scenes,tasks,root=PRIVATE),'private record mismatch')
    proof=verify(tasks,scenes,report)
    decisions=keyed(report['rows'],ids=IDS)
    require(not report['scores'] and all(x['decision']=='hold' and not x['signed'] and
            not x['ready'] and not x['technical'] and x['usage']=='unknown' for x in decisions.values()),
            'new decision or package requires a new cutoff')
    require(all(t['a_id'] in proof['unapproved'][t['track']] for t in tasks),'missing unapproved identity')
    details={}
    for n in range(15,23):
        for i,r in keyed(B/PHASE[n]/'findings.csv').items():
            require(i not in details and (queue[i]['stage']=='P5.'+str(n) or
                   (queue[i]['stage']=='P5.14' and n==15)), 'wrong batch')
            details[i]=dict(r,**{k:v for k,v in disputes.get(i,{}).items() if k=='next_step'})
            if i in disputes:
                details[i]['primary_gap']=disputes[i]['reason']
    require(set(details)==IDS, 'missing disposition')
    return tasks,scenes,report,proof,details


def report_files(private=False):
    tasks,scenes,report,proof,details=acquire(private)
    tasks=keyed(tasks)
    queue=keyed(B/'queue.csv')
    decisions=keyed(report['rows'])
    # This is a frozen technical cutoff with no handoff evidence. A packet or decision changes the cutoff.
    submitted=set()
    admitted={t['task_id'] for t in report['scores']}
    candidates=set(tasks)
    main={i for i,x in queue.items() if x['pool']=='主攻'}
    cohorts={'original':candidates,'primary':main,'submitted':submitted,'admitted':admitted}
    reasons={i:x['primary_gap'] for i,x in details.items()}
    reasons_index={i:dict(queue[i],status=t['status'],usage=decisions[i]['usage'],
                          reason=reasons[i],group=t['isolation_group']) for i,t in tasks.items()}
    dist=[]
    bias={}
    for name,items in cohorts.items():
        n=len(items)
        sample=[reasons_index[i] for i in sorted(items)]
        for field in ('source_batch','family','track','group','usage','status','reason'):
            all_values={r[field] for r in reasons_index.values()}
            sub=Counter(x[field] for x in sample)
            for v in sorted(all_values):
                dist.append(dict(cohort=name,field=field,value=v,number=sub[v],total=n,
                                 share=round(sub[v]/n,6) if n else ''))
        late=sum(x['source_batch']==LATE for x in sample)
        bias[name]=dict(n=n,unit='task' if name=='admitted' else 'id',
              groups=len({x['group'] for x in sample}),batches=len({x['source_batch'] for x in sample}),
              tracks={k:sum(x['track']==k for x in sample) for k in TRACKS},
              late_batch=late,late_fraction=round(late/n,6) if n else None,
              families=dict(Counter(x['family'] for x in sample)),
              missing_families=sorted({x['family'] for x in queue.values()}-{x['family'] for x in sample}))
    rolling=[]
    covered=set()
    for batch in load(B/'batches.csv'):
        part=batch['members'].split()
        require(not covered.intersection(part) and 2<=len(part)<=5,'nonexclusive work batch')
        covered.update(part)
        groups={queue[i]['isolation_group'] for i in covered}
        usage={i for i,x in queue.items() if x['isolation_group'] in groups}
        for track in (*TRACKS,'all'):
            def select(vals):
                return {i for i in vals if track=='all' or tasks[i]['track']==track}
            new=select(part)
            done=select(covered)
            rolling.append(dict(stage=batch['stage'],batch=batch['batch'],track=track,
                   processed=len(new),cumulative=len(done),cumulative_groups=len({tasks[i]['isolation_group'] for i in done}),
                   usage_scope=len(select(usage)),technical_incomplete=len(done),usage_unknown=len(select(usage)),
                   only_usage_pending=0,ready=0,submitted=0,returned=0,signed=0,admit=0,merge=0,development=0,
                   exclude=0,signed_hold=0,unsigned_hold=len(done),freezable=0,frozen=0,
                   new_approvals=0,withdrawn=0,net_approvals=0,unblocked=0,
                   newly_blocked=sum(queue[i]['base_status']!=tasks[i]['status'] for i in new),
                   next_action=batch['focus']))
    require(covered==IDS and len(rolling)==90, 'incomplete batches')
    status=keyed(load(B/'STATUS.csv'),ids=IDS)
    for i,s in status.items():
        require(s['technical_review']=='checked' and s['decision']==decisions[i]['decision']
                and s['track']==tasks[i]['track'] and s['isolation_group']==tasks[i]['isolation_group']
                and s['signoff']=='none','ledger drift '+i)
    return {R/'rescan.json':encoded(report),R/'independent.json':encoded(proof),
            R/'bias.json':encoded(bias),R/'distribution.csv':table(dist),R/'batches.csv':table(rolling)}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    compare(current())
    compare(report_files(a.private),a.create)
    print('120 IDs, 30 batches, per-ID agreement, both tracks withheld.')
