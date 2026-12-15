"""Keep observations scoped to a platform, source tree and lock. Supplemental results cannot change main outcomes."""
from core import *
from direct_reads import CHOICE,BASE
from change_links import headers,manifest,unique
import argparse

def direct_links():
    from intake import gate
    source=gate.production()[3]
    records=[]
    for i in CHOICE:
        archive=manifest(i)
        actual={k:load(BASE/i/k/'one/receipt.json')['files']for k in ('old','reference')}
        linked=set()
        for h in {m['sha256'] for m in original(i)['members'] if 'reference_fix_patch' in m['roles'] and m['sha256']!=EMPTY}:
            for stamp,name,x,y in headers(blob(h),set(source[i]['fix_commits'])):
                path=unique(archive['old'],name,x)
                if not path or unique(archive['reference'],name,y)!=path:continue
                if archive['old'][path][1]==archive['reference'][path][1]:continue
                if all(actual[k].get(path)==archive[k][path][1]for k in actual):linked.add(path)
        records.append(dict(a_id=i,read_on_both=len(linked),files_digest=fingerprint(sorted(linked))))
    return records

def render(records):
    views=keyed(OUT/'P5.43/effective-views.csv')
    paths=keyed(OUT/'P5.43/review.csv')
    linked=keyed(OUT/'P5.43/changes.csv')
    direct=keyed(records,ids=CHOICE)
    B=MAC/'batches'
    primary=[r for p in sorted(B.glob('P5.*/observations.csv'))for r in load(p)]
    compat=[r for p in sorted(B.glob('P5.*/compatibility.csv'))for r in load(p)]
    native=load(B/'P5.30/supplementary.csv')
    clean=load(OUT/'P5.43/direct-inputs.csv')
    rows=[]
    for i in members(43):
        first=[r for r in primary if r['a_id']==i]
        require(len(first)==8 and len({(r['side'],r['run'],r['role'])for r in first})==8,'missing primary observation')
        legacy=[r for r in compat if r['a_id']==i]
        aux=[r for r in native if r['a_id']==i]
        rerun=[r for r in clean if r['a_id']==i]
        obs=OLD[i]
        require(obs['new_primary_public']==obs['new_primary_private'],'mixed outcome')
        message='核当前目标和单题维护工作树'
        if i in CHOICE:
            require(len(rerun)==2 and all(int(r['turns'])==2 for r in rerun)
               and int(direct[i]['read_on_both'])<=int(linked[i]['both_linked_files']),'missing original checks')
            message='历史清单和原锁的正常控制可编译，核主配置与原依赖差异'
        elif i in ('A-024','A-026'):
            require(len(legacy)==8 and all(r['compile']==r['miri']=='pass' for r in legacy),'compatibility evidence')
            message='主配置构建受阻，兼容工具链的正常观察单列'
        elif i=='A-022':
            require(len(aux)==8 and all(r['mode']=='native_legal_only' and r['observation']=='pass' for r in aux),'native evidence')
            message='解释器不支持，普通本机的合法观察单列'
        rows.append(dict(a_id=i,batch=ROSTER[i]['batch'],original=obs['v4'],prior=obs['prior_cohort'],
                         primary=obs['new_primary_public'],primary_pass=sum(r['miri']=='pass' for r in first),
                         compatibility_pass=sum(r['miri']=='pass' for r in legacy),compatibility_total=len(legacy),
                         native_control_pass=sum(r['observation']=='pass' for r in aux),
                         prior_project_control_pass=obs['additional_locked_observations'],
                         new_checks=sum(int(r['turns'])for r in rerun),
                         primary_read_linked=linked[i]['both_read_files'],
                         historical_lock_read_linked=direct.get(i,{}).get('read_on_both',0),
                         review=views[i]['current'] if i in views else 'hold',visibility_left=paths[i]['issues'] if i in paths else '',
                         conclusion=message,next_check=obs['next_action'],technical='incomplete',handoff='none',frozen=False))
    totals=dict(cases=len(rows),primary=dict(Counter(r['primary']for r in rows)),
                review=dict(Counter(r['review'] for r in rows)),
                original_compile_observations=sum(r['new_checks']for r in rows),
                complete=0,submitted=0,approved=0,net=0,active_frozen=0)
    return {'results.csv':table(rows),'summary.json':encoded(totals),'direct-links.csv':table(records)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(a.private or not a.create,'controlled inputs required')
    rec=direct_links() if a.private else load(OUT/'P5.43/direct-links.csv')
    output(43,render(rec),a.create)
    print(load(OUT/'P5.43/summary.json'))
