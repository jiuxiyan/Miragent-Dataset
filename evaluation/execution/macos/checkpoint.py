"""Recompute the unsigned per-batch snapshot, including the initially unregistered cohort."""
import argparse
from collections import Counter
from catalog import EX,EV,HERE,PRIVATE,sha,compare,encoded,keyed,load,queue,require,table
from intake import scan


def empty(r):
    return all(r[k]=='0' for k in ['v4_registered_targets','v4_matched_public','v4_matched_private'])


def snapshot(phase):
    q=queue()
    if phase<'P5.36':
        # Keep earlier checkpoints reproducible after an actual new packet arrives.
        previous=PRIVATE/'pre36-unsigned.json'
        require(sha(previous.read_bytes())=='379285bd5befdfcea7c6a031949afc322b986d32729acf3d7a1d86675bfc7bd3',
                'unsigned checkpoint changed')
        live=load(previous)
    else:live=scan()
    require(not live['scores'] and not live['summary']['signed'] and not live['summary']['ready'],
            'signed scope changed, retain this snapshot and use release comparison')
    records=keyed(live['rows'])
    views=load(EV/'data/recovered/project-views.csv')
    projects=keyed(HERE/'dependencies/pairs.csv')
    missing=load(HERE/'recovery.json')['cases']
    require(sum(empty(r) for r in q.values())==75,'unregistered cohort drift')
    active={i:r for i,r in q.items() if r['phase']<=phase}
    cases=keyed([r for f in sorted((HERE/'batches').glob('P5.*/cases.csv'))
                 if f.parent.name<=phase for r in load(f)])
    blocked=[]
    groups=[]
    for i,r in active.items():
        if r['v4_status']!='阻塞':continue
        v=[x for x in views if x['a_id']==i]
        s=cases.get(i)
        if not s:require(i in missing,'missing review '+i)
        findings=s['assessment'] if s else '原入口和同批原件仍无命中，现存发行包只核身份及依赖'
        next_step=s['next_step'] if s else r['recheck_when']
        if i in ('A-094','A-066','A-032'):
            direct=[t for t in load(HERE/'batches/P5.32/original.csv') if t['a_id']==i]
            require(len(direct)==(4 if i=='A-032' else 8) and all(t['miri']=='pass' for t in direct),'direct drift')
            if i=='A-094':
                findings+='。原锁复测两端通过'
                next_step='核新旧锁差异适用性，与 A-061、078 联查用途和各轨任务边界'
        if i=='A-069':
            macro=load(HERE/'batches/P5.32/macro.csv')
            require(len(macro)==8 and all(t['miri']=='pass' for t in macro),'macro drift')
            findings+='，8 项通过'
        blocked.append(dict(a_id=i,phase=r['phase'],batch=r['batch'],track=r['track'],group=r['isolation_group'],
            original_old=sum(x['binding']=='old' for x in v),original_reference=sum(x['binding']=='reference' for x in v),
            other_views=sum(x['binding'] not in ['old','reference'] for x in v),
            old_dependencies=projects[i]['old_active'],reference_dependencies=projects[i]['reference_active'],
            prior_entry=projects[i]['prior_entry'],assessment=findings,technical=records[i]['technical'],
            usage=records[i]['usage'],owner=r['first_owner'],next_step=next_step,decision=records[i]['decision']))
    def rollup(ids,cut,batch,track):
        rec=[records[i] for i in ids]
        require(all(r['handoff']=='none' and not r['signed'] and not r['ready'] and
                    r['usage']=='unknown' and r['decision']=='hold' for r in rec),'new handoff or decision')
        tech=[r['a_id'] for r in rec if r['technical']]
        subset=[i for i in ids if empty(q[i])]
        return dict(through=cut,batch=batch,track=track,cases=len(ids),blocked_v4=sum(q[i]['v4_status']=='阻塞' for i in ids),
                    original_missing=sum(i in missing for i in ids),unregistered_v4=len(subset),
                    unregistered_technical=sum(i in tech for i in subset),unregistered_handoffs=0,unregistered_frozen=0,
                    technical=len(tech),technical_ids=' '.join(tech),technical_incomplete=len(ids)-len(tech),
                    technical_waiting_usage=len(tech),ready_not_sent=0,submitted_pending=0,returned=0,authorized=0,
                    approved_unfrozen=0,blocked_to_frozen=0,newly_frozen=0,removed=0,net=0,frozen=0)
    for batch in dict.fromkeys(r['batch'] for r in active.values()):
        members=[i for i,r in active.items() if r['batch']==batch]
        for track in sorted({q[i]['track'] for i in members}):
            ids=[i for i in members if q[i]['track']==track]
            groups.append(rollup(ids,q[ids[0]]['phase'],batch,track))
    for track in ('runtime','compile'):
        groups.append(rollup([i for i,r in active.items() if r['track']==track],phase,'all',track))
    total=rollup(list(active),phase,'all','all')
    total.update(gap_114=114,gap_120=120,ceiling_if_six_not_recovered=len(q)-len(missing),
                 theoretical_ceiling=len(q),denominator=None,repair_rate=None)
    require(len(blocked)==total['blocked_v4'] and total['ceiling_if_six_not_recovered']==114,'snapshot drift')
    return blocked,groups,total


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--phase',required=True,choices=['P5.'+str(i) for i in range(32,37)])
    arg.add_argument('--create',action='store_true')
    opt=arg.parse_args()
    p=HERE/'batches'/opt.phase
    blocked,groups,total=snapshot(opt.phase)
    compare({p/'blocked.csv':table(blocked),p/'batches.csv':table(groups),p/'checkpoint.json':encoded(total)},opt.create)
    print(total)
