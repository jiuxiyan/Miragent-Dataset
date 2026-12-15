"""Reconcile the two clean compiler logs per side of the four runtime tasks with build blockers."""
from core import *
import argparse,json
from itertools import product
from pathlib import PurePosixPath

ROOT=OUT/'P5.46'
CASES={'A-072':'路径依赖的构建检查未通过，注册表依赖的正常对照另列',
       'A-093':'主工具链已移除旧特性。内联与直接清单的版本归属分开核定',
       'A-105':'历史语法不被主工具链接受。仍需能对应原工程的版本依据',
       'A-107':'两端库均受当前编译检查限制，保留原检查强度和独立目标范围'}

def collected():
    rows=[]
    for i in sorted(CASES):
        for side in ['old','reference']:
            by=[]
            for turn in ('a','b'):
                p=PRIVATE/'compiler-reads'/turn/i/side
                doc=load(p/'result.json')
                require(doc['a_id']==i and doc['side']==side and doc['status']=='compile_failed' and
                       doc['compiler_exit']!=0 and doc['env']==fingerprint(load(MAC/'environment.json')) and
                       doc['package']==TASKS[i]['source_sha256' if side=='old' else 'reference_sha256'] and
                       doc['lock']==load(PRIVATE/'projects'/i/side/'result.json')['locked'] and
                       all((p/k).resolve()==p/k and sha((p/k).read_bytes())==v for k,v in doc['evidence'].items()),
                       'incorrect compile evidence')
                log=[json.loads(s)for s in (p/'cargo.jsonl').read_bytes().splitlines()]
                require(log[-1]['reason']=='build-finished' and log[-1]['success'] is False,'not a failed build')
                failures=[x for x in log if x['reason']=='compiler-message' and x['message']['level']=='error']
                require(failures and all(PurePosixPath(x['manifest_path']).parent.name=='subject'
                       and x['target']['kind']==['lib'] for x in failures),'unresolved diagnostic origin')
                group=Counter((x['message'].get('code') or {}).get('code','syntax')for x in failures)
                by.append((dict(group),failures[0]['target']['edition'],doc['lock'],sha((p/'cargo.jsonl').read_bytes())))
            require(by[0][:3]==by[1][:3] and by[0][-1]!=by[1][-1],'unstable or identical build logs')
            rows.append(dict(a_id=i,side=side,repeats=2,edition=by[0][1],location='library_compile',
                errors_per_build=sum(by[0][0].values()),category_count=len(by[0][0]),repeated_category_set=True,
                history=fingerprint(by),lock=by[0][2],runtime_count=0))
    return rows

def render(rows):
    require(len(rows)==8 and {(x['a_id'],x['side'])for x in rows}==set(product(CASES,['old','reference'])) and
            all(int(x['repeats'])==2 and int(x['runtime_count'])==0 and x['location']=='library_compile' and
            str(x['repeated_category_set'])=='True' and int(x['errors_per_build'])>=int(x['category_count'])>0 for x in rows),
            'invalid build summary')
    supp=load(MAC/'batches/P5.30/supplementary.csv')
    obs=[r for f in sorted((MAC/'batches').glob('*/observations.csv'))for r in load(f)]
    summary=[]
    for i,note in CASES.items():
        a=[r for r in obs if r['a_id']==i]
        require(len(a)==8 and all(r['compile']=='failed' and r['miri']=='not_run' for r in a),
                'primary profile changed')
        alternate=[v for v in supp if v['a_id']==i]
        require(len(alternate)==(8 if i=='A-072' else 0) and
                all(v['observation']=='pass' and v['mode']=='registry_legal_miri' for v in alternate),
                'alternate build scope changed')
        summary.append(dict(a_id=i,primary_client_checks=len(a),primary_runs=0,registry_normals=len(alternate),
            views=OLD[i]['views'],explanation=note,independent_disposition='pending',formal_credit=0))
    return {'build-inputs.csv':table(rows),'build-scope.csv':table(summary)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('private','create'):p.add_argument('--'+k,action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'controlled logs required')
    rows=collected() if a.private else load(ROOT/'build-inputs.csv')
    output(46,render(rows),a.create)
    print('accepted',len(rows),'two-round compile records, no runtime credit')
