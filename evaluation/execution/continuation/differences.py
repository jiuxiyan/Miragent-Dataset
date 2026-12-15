"""Distinguish an inconsistent assertion from a difference in otherwise successful output."""
from core import *
import argparse
from benign import BASE, STAGE, CASES, KINDS

def diagnostics():
    rows=load(STAGE/'observations.csv')
    values={}
    for r in rows:
        if r['a_id']!='A-116':continue
        path=BASE/r['series']/r['a_id']/r['side']/r['round']/(r['role']+'-miri.stdout')
        data=path.read_bytes()
        require(path.resolve()==path and sha(data)==r['output_sha256'] and r['outcome']=='pass'
            and re.fullmatch(rb'\d+ \d+\n',data),'unverified normal accounting output')
        key=(r['role'],r['side'])
        values.setdefault(key,set()).add(tuple(map(int,data.split())))
    result=[]
    for role in KINDS:
        (u,v),=values[role,'old']
        (a,b),=values[role,'reference']
        require(4000<=u+v<=4096 and 4000<=a+b<=4096,'unexplained capacity')
        result.append(dict(a_id='A-116',role=role,used_delta=a-u,free_delta=b-v,
            reported_total_delta=(a+b)-(u+v),comparison='reference_minus_old'))
    return result

def validate(diffs):
    rows=load(STAGE/'observations.csv')
    before=load(STAGE/'summary.json')
    require(len(diffs)==2 and {r['role'] for r in diffs}==set(KINDS) and all(r['a_id']=='A-116'
        and int(r['used_delta'])==0 and int(r['free_delta'])==int(r['reported_total_delta'])==-6
        and r['comparison']=='reference_minus_old' for r in diffs),'invalid scope or delta')
    checks={}
    for i in sorted(CASES):
        a=[r for r in rows if r['a_id']==i]
        if i in before['matched_miri']:label='repeated_miri'
        elif i in before['matched_native']:label='native_only'
        elif i=='A-089':
            for role in KINDS:
                require({(r['side'],r['outcome']) for r in a if r['role']==role}==
                    {('old','assertion'),('reference','pass')},'lost opposing observations')
            label='assertion_differs'
        elif i=='A-116':
            require(len(a)==8 and all(r['outcome']=='pass'for r in a),'missing successful checks')
            for role in KINDS:
                role_rows=[r for r in a if r['role']==role]
                require(len({r['output_sha256']for r in role_rows})==2 and all(
                    len({r['output_sha256']for r in role_rows if r['side']==side})==1
                    for side in ['old','reference']),'accounting observations changed')
            label='output_differs'
        else:raise ValueError('unclassified observation')
        checks[i]=label
    affected={i for i,v in checks.items()if v.endswith('_differs')}
    require(set(before['new_disagreements'])==affected and not affected.intersection(members(45)),'dispute drift')
    return {'accounting.csv':table(diffs),'distinctions.json':encoded(dict(cases=checks,
         prior_disputes=len(members(45)),new_flags=len(affected),review_set=sorted(affected|set(members(45))),
         independent_rulings=0,formal_credit=0))}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'original outputs required')
    output(46,validate(diagnostics() if a.private else load(STAGE/'accounting.csv')),a.create)
    print(load(STAGE/'distinctions.json'))
