"""Verify captured metadata/compile/Miri records, retaining all errors and adaptations."""
import argparse
from collections import Counter
from pathlib import Path
import json
import re

from catalog import (EX,HERE,PRIVATE,V4,compare,encoded,fingerprint,keyed,load,queue,require,sha,table)
from normal import ROLES,OUT,CLIENTS
from projects import WORK


def phase_result(d,row,phase):
    if not row:return 'not_run'
    if row['status']=='timeout':return 'timeout'
    for name in ['stdout','stderr']:
        path=d/(phase+'.'+name)
        require(path.resolve()==path and sha(path.read_bytes())==row[name+'_sha256'],'changed raw receipt')
    require((row['code']==0)==(row['status']=='ok'),'exit code mismatch')
    if row['code']==0:return 'pass'
    if phase.endswith('-miri'):
        desc=(d/(phase+'.stderr')).read_text(errors='replace')
        if 'assertion' in desc and 'panicked' in desc:return 'assertion'
        if 'unsupported operation' in desc:return 'unsupported'
    return 'failed'


def inspect(i,run,side,env,work=WORK):
    require(re.fullmatch('[A-Za-z0-9_-]+',run),'invalid run')
    d=OUT/run/i/side
    require(d.resolve()==d,'nonlocal output')
    result=load(d/'result.json')
    config=load(work/i/side/'result.json')
    require(result['profile_sha256']==env and result['profile']=='dev' and
            all(result[x]==config[y] for x,y in [('side','side'),('a_id','a_id'),('graph','graph'),
            ('tree','tree'),('archive','archive'),('lock','locked'),('host','host')]), 'out-of-profile record')
    meta=phase_result(d,result['metadata'],'metadata')
    if meta=='pass':
        require(set(result['attempts'])==set(ROLES),'missing client')
    out=[]
    for role in ROLES:
        a=result['attempts'].get(role,{})
        code=d/(role+'.rs')
        if not code.exists():code=CLIENTS/i/(role+'.rs')
        require(code.resolve()==code and code.is_file(),'client missing')
        h=sha(code.read_bytes())
        if a:require(h==a['client'],'stale client '+i)
        chk=phase_result(d,a.get('check'),role+'-check')
        runstatus=phase_result(d,a.get('miri'),role+'-miri')
        require((chk=='pass')==(runstatus!='not_run'),'stage mismatch')
        stdout=''
        if runstatus=='pass':
            stdout=sha((d/(role+'-miri.stdout')).read_bytes())
        out.append(dict(a_id=i,run=run,side=side,role=role,metadata=meta,compile=chk,miri=runstatus,
                        adapted=bool(result['adapter']),client_sha256=h,stdout_sha256=stdout,
                        evidence_sha256=fingerprint([result['metadata'],a,sha((d/'client.toml').read_bytes())])))
    require(len(set(x['client_sha256'] for x in out))==2,'duplicated control')
    return out


def summary(rows):
    require(len(rows)==8 and len({(x['run'],x['side'],x['role']) for x in rows})==8,'two full runs needed')
    states={}
    for role in ROLES:
        sub=[x for x in rows if x['role']==role]
        require(len({x['client_sha256'] for x in sub})==1,'changed client between arms')
        for side in ('old','reference'):
            pair=[x for x in sub if x['side']==side]
            require(len(pair)==2,'arm missing')
            if len({(x['metadata'],x['compile'],x['miri'],x['stdout_sha256']) for x in pair})!=1:
                states[role]='repeat_differs'
                break
        else:
            if any(x['metadata']!='pass' for x in sub):states[role]='metadata_blocked'
            elif any(x['compile']!='pass' for x in sub):states[role]='compile_blocked'
            elif any(x['miri']!='pass' for x in sub):
                states[role]='miri_'+'_'.join(sorted({x['miri'] for x in sub if x['miri']!='pass'}))
            elif len({x['stdout_sha256'] for x in sub})!=1:states[role]='output_differs'
            else:states[role]='matched'
    return states


def audit(spec):
    plan=queue()
    phase=spec['phase']
    active=[i for i,r in plan.items() if r['phase']==phase]
    require(set(spec['checks'])<=set(active),'case outside batch')
    allrows=[]
    cfg=load(HERE/'baseline.json')['environment']
    for i,pair in spec['checks'].items():
        require(len(pair)==len(set(pair))==2,'two runs')
        data=[]
        for run in pair:
            for side in ('old','reference'):
                data.extend(inspect(i,run,side,cfg))
        summary(data)
        allrows.extend(data)
    other=[]
    for i,pair in spec.get('compat',{}).items():
        require(i in spec['checks'] and len(pair)==len(set(pair))==2,'compatibility series')
        for run in pair:
            for side in ('old','reference'):
                other.extend(inspect(i,run,side,fingerprint(load(HERE/'compatibility.json'))))
    return allrows,other


def report(spec,raw,secondary):
    plan=queue()
    digest=keyed(HERE/'dependencies/pairs.csv')
    phase=spec['phase']
    base=HERE/'batches'/phase
    result={base/'observations.csv':table(raw)}
    if secondary:result[base/'compatibility.csv']=table(secondary)
    summary_rows=[]
    for i,r in plan.items():
        if r['phase']!=phase:continue
        part=[x for x in raw if x['a_id']==i]
        more=[x for x in secondary if x['a_id']==i]
        states=summary(part) if part else {k:'separate' for k in ROLES}
        compat=summary(more) if more else {}
        note=spec['notes'][i]
        summary_rows.append(dict(a_id=i,batch=r['batch'],track=r['track'],isolation_group=r['isolation_group'],
            v4_status=r['v4_status'],old_active=digest[i]['old_active'],reference_active=digest[i]['reference_active'],
            public=states['public'],private=states['private'],adapted=any(x['adapted'] in (True,'True') for x in part),
            compat=' '.join(k+'='+v for k,v in compat.items()),assessment=note[0],next_step=note[1],
            prior_evidence=r['v4_evidence']))
    require({x['a_id'] for x in summary_rows}==set(spec['notes']),'scope mismatch')
    for label,rows in [('checks',raw),('compat',secondary)]:
        require({(i,run,side,role) for i,pair in spec.get(label,{}).items() for run in pair
                 for side in ('old','reference') for role in ROLES}==
                {(x['a_id'],x['run'],x['side'],x['role']) for x in rows},'missing or unexpected receipt')
    result[base/'cases.csv']=table(summary_rows)
    joined=dict(phase=phase,cases=len(summary_rows),client_pairs=len(spec['checks']),checks=len(raw),
                compile=Counter(x['compile'] for x in raw),miri=Counter(x['miri'] for x in raw),
                matching_both=sum(x['public']==x['private']=='matched' for x in summary_rows),
                compatibility_checks=len(secondary),compatibility_miri=Counter(x['miri'] for x in secondary),
                source_sha256=fingerprint(spec))
    result[base/'summary.json']=encoded(joined)
    return result


def verify(base,private=False,create=False):
    spec=load(base/'scope.json')
    require(not create or private,'creation requires controlled input')
    require(base.name==spec['phase'],'phase mismatch')
    if private:raw,secondary=audit(spec)
    else:
        raw=load(base/'observations.csv')
        secondary=load(base/'compatibility.csv') if spec.get('compat') else []
    compare(report(spec,raw,secondary),create)
    print(load(base/'summary.json'))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase')
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    args=ap.parse_args()
    for base in sorted((HERE/'batches').glob('P5.*')):
        if (base/'scope.json').exists() and (not args.phase or args.phase==base.name):
            verify(base,args.private,args.create)
