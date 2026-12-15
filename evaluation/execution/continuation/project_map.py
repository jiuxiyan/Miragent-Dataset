"""Static attribution of unassigned Cargo views. No execution or transfer of roles between IDs."""
from core import *
from unbound import contents, data_for
import argparse
from functools import lru_cache
from pathlib import PurePosixPath
sys.path.insert(0,str(EX.parent))
from project_audit import inspect_project,tomllib,_deps

def prior_controls():
    B=MAC/'batches'
    rows=[v for f in sorted(B.glob('P5.*/original.csv'))+[B/'P5.36/late.csv',B/'P5.36/alternative-records.csv'] for v in load(f)]
    return {(r['a_id'],r['side'],r['source_manifest'],r['lock']) for r in rows}

def anchors():
    owners=defaultdict(set)
    rels=defaultdict(set)
    registered=set()
    conflicts=defaultdict(set)
    for i in ROSTER:
        ix=original(i)
        roots={}
        for q in ix['projects']:
            registered.add((i,q['binding'],q['manifest_sha256'],q['lock_sha256']))
            for part in q['instances']:
                roots[(part['artifact_id'],part['root'])]=q['binding']
        for m in ix['members']:
            h=m['sha256']
            if h==EMPTY:continue
            if 'functional_test' in m['roles']:conflicts[i].add(h)
            if 'harness_entry' not in m['roles']:continue
            owners[h].add(i)
            path=PurePosixPath(m['member'])
            for parent in path.parents:
                if (m['artifact_id'],str(parent)) in roots:
                    rels[i,h].add(path.relative_to(parent).as_posix())
                    break
    return owners,rels,registered,conflicts

def find():
    raw,_,_=contents()
    data=lru_cache(None)(data_for)
    control=prior_controls()
    owners,rels,registered,conflicts=anchors()
    @lru_cache(None)
    def candidates(h):
        try:m=tomllib.loads(data(h).decode('utf-8-sig'))
        except (UnicodeError,ValueError):return []
        return [i for i,t in TASKS.items() if any(_deps(m,t['crate'])) or m.get('package',{}).get('name')==t['crate']]
    grouped=defaultdict(set)
    found=set()
    unique=set()
    total=0
    for art,items in sorted(raw.items()):
        children=defaultdict(set)
        for n,(h,size) in items.items():
            if not size or not n.endswith('.rs') or h not in owners:continue
            path=PurePosixPath(n)
            for p in path.parents:
                if (p/'Cargo.toml').as_posix() in items:
                    children[p].add((path.relative_to(p).as_posix(),h))
                    break
        for n,(h,size) in items.items():
            if n.rsplit('/',1)[-1]!='Cargo.toml':continue
            p=PurePosixPath(n).parent
            lock=items.get(str(p/'Cargo.lock'),('',0))[0]
            if not lock:continue
            total+=1
            unique.add((h,lock))
            for i in candidates(h):
                check=inspect_project(TASKS[i],data(h),data(lock),str(p))
                side=check['binding']
                if side not in ('old','reference') or check['lock_state']!='linked':continue
                key=(i,side,h,lock)
                found.add((*key,check['layout']))
                if check['layout']!='direct':continue
                for rel,entry in children[p]:
                    if owners[entry]!={i} or rel not in rels[i,entry]:continue
                    grouped[key].add((art,str(p),rel,entry))
    require(len(unique)==406 and total==4052,'unassigned root counts changed')
    detail={}
    views=[]
    for key,locs in sorted(grouped.items()):
        i,side,h,k=key
        alias=fingerprint([*key,'same-member-identity'])
        values={r[3] for r in locs}
        require(all(owners[entry]=={i} for entry in values),'ambiguous origin')
        detail[alias]=dict(a_id=i,side=side,manifest=h,lock=k,locations=sorted(locs))
        views.append(dict(a_id=i,side=side,group=ROSTER[i]['isolation_group'],key=alias,
             binding='registered_pair' if key in registered else 'additional_pair',
             existing_normal_observation=key in control,occurrences=len({(a,p)for a,p,_,_ in locs}),
             unique_entries=len(values),overlap_with_control_label=len(values&conflicts[i]),
             original_process='unverified',locations_digest=fingerprint(sorted(locs))))
    coverage=[]
    for i in ROSTER:
        part=[r for r in views if r['a_id']==i]
        byside={}
        for side in ('old','reference'):
            byside[side+'_related']=sum(1 for a,s,h,k,lay in found if i==a and side==s and lay=='direct')
            byside[side+'_linked']=sum(1 for r in part if r['side']==side)
            byside[side+'_extra']=sum(1 for r in part if r['side']==side and r['binding']=='additional_pair')
            byside[side+'_unseen']=sum(1 for r in part if r['side']==side and r['binding']=='additional_pair'
                                     and not r['existing_normal_observation'])
        coverage.append(dict(a_id=i,phase=ROSTER[i]['phase'],prior_extra_reference=OLD[i]['candidate_reference_projects'],
             **byside,inline_version_only=sum(1 for a,s,h,k,lay in found if i==a and lay=='inline'),
             process_verified=False))
    return views,coverage,detail

def render(views,coverage):
    by=keyed(coverage,ids=IDS)
    keyed(views,'key')
    for v in views:
        i=v['a_id']
        require(v['side']in ('old','reference') and v['group']==ROSTER[i]['isolation_group']
            and v['original_process']=='unverified' and v['binding']in ('registered_pair','additional_pair') and
            0<=int(v['overlap_with_control_label'])<=int(v['unique_entries']) and int(v['unique_entries'])>0
            and int(v['occurrences'])>0 and str(v['existing_normal_observation'])in ('True','False'),'bad linked view')
    for i,r in by.items():
        require(str(r['prior_extra_reference'])==OLD[i]['candidate_reference_projects'] and
               r['phase']==ROSTER[i]['phase'] and str(r['process_verified'])=='False','prior view changed')
        for side in ('old','reference'):
            part=[q for q in views if q['a_id']==i and q['side']==side]
            extra=[q for q in part if q['binding']=='additional_pair']
            require(int(r[side+'_related'])>=len(part)==int(r[side+'_linked']) and len(extra)==int(r[side+'_extra']) and
                int(r[side+'_unseen'])==sum(str(q['existing_normal_observation'])=='False' for q in extra),'anchor mismatch')
    stats={'unassigned_pairs':4052,'distinct_pairs':406,'linked_views':len(views),'process_confirmed':0}
    for name,values in [('all',list(ROSTER)),('stage',members(44))]:
        stats[name]={}
        for col in ('old_linked','reference_linked','old_extra','reference_extra','old_unseen','reference_unseen'):
            stats[name][col]={'cases':sum(int(by[i][col])>0 for i in values),'views':sum(int(by[i][col]) for i in values)}
    return {'links.csv':table(views),'coverage.csv':table(coverage),'link-summary.json':encoded(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'original material required')
    loc=OUT/'P5.44'
    if a.private:
        views,coverage,details=find()
        compare({CONTROL/'same-root.json':encoded(details)},a.create)
    else:views,coverage=load(loc/'links.csv'),load(loc/'coverage.csv')
    output(44,render(views,coverage),a.create)
    print(load(loc/'link-summary.json'))
