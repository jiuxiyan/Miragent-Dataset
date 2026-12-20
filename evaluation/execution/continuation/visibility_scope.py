"""Map unresolved visibility questions to verified compiler input inventories without exposing paths."""
from core import *
import argparse
from localized import QUESTION

DEST=OUT/'P5.48'
REVIEW=keyed(OUT/'P5.43/review.csv')
HOLD=[i for i in ROSTER if i in REVIEW and int(REVIEW[i]['unresolved'])]
SUMMARY={(r['a_id'],r['side']):r for r in load(MAC/'provenance/compiler.csv')}

def reads(i,side):
    r=SUMMARY[i,side]
    records=[load(PRIVATE/'compiler-reads'/turn/i/side/'result.json')for turn in ('a','b')]
    for turn,v in zip(('a','b'),records):
        require(fingerprint(v)==r['receipt_'+turn] and v['a_id']==i and v['side']==side and
                 v['status']==r['status'] and v['package']==r['archive']and fingerprint(v['files'])==r['source_sha256']
                 and v['env']==fingerprint(load(MAC/'environment.json')),'unverified compiler trace')
    require(records[0]['files']==records[1]['files'],'different file inventories')
    return records[0]['files'] if r['status']=='source_verified' else None

def inspect():
    details=load(CONTROL/'view-details.json')
    require(set(details)==set(REVIEW),'missing view records')
    matrix=[]
    for i in HOLD:
        report=REVIEW[i]
        items=details[i]
        require(fingerprint(items)==report['detail_digest']and len({n for n,h,c,b in items})==len(items)==int(report['total']),
                'projection inputs changed')
        old=reads(i,'old')
        ref=reads(i,'reference')
        tally=Counter()
        for n,h,c,after in items:
            if after or c=='test_only':continue
            require(c in QUESTION and (h!=EMPTY or c=='empty') and (old is None or n not in old or old[n]==h),'source mismatch')
            status='unknown' if old is None else 'read' if n in old else 'unobserved'
            other='unknown' if ref is None else 'observed_path' if n in ref else 'unobserved_path'
            tally[c,status,other]+=1
        for (reason,src,reference),count in sorted(tally.items()):
            matrix.append(dict(a_id=i,issue=reason,old=src,reference=reference,files=count))
    return matrix

def render(matrix):
    require(len({(r['a_id'],r['issue'],r['old'],r['reference'])for r in matrix})==len(matrix)
            and {r['a_id'] for r in matrix}==set(HOLD),'visibility records')
    bycase=[]
    totals=Counter()
    issues=Counter()
    for i in HOLD:
        rows=[x for x in matrix if x['a_id']==i]
        need=REVIEW[i]
        require({x['issue'] for x in rows}==set(need['issues'].split())and
              sum(int(x['files'])for x in rows)==int(need['unresolved']),'unresolved ranges changed')
        count=Counter()
        for r in rows:
            n=int(r['files'])
            require(n>0 and r['old']in {'read','unobserved','unknown'} and
                 r['reference']in {'unknown','observed_path','unobserved_path'} and
                 (r['old']=='unknown')==(SUMMARY[i,'old']['status']!='source_verified') and
                 (r['reference']=='unknown')==(SUMMARY[i,'reference']['status']!='source_verified'),
                 'invalid observation type')
            count[r['old']]+=n
            totals[r['old']]+=n
            issues[r['issue']]+=n
            if r['reference']=='observed_path':count['same_path']+=n
        action=('先恢复可核的编译输入，保留全部疑点' if count['unknown']else
                '逐文件核文档、测试和上下文边界，保留已读源码作用域'if count['read']else
                '核条件编译、其他配置和工程入口，未观察到读取不足以排除该文件')
        bycase.append(dict(a_id=i,batch=ROSTER[i]['batch'],files=int(need['unresolved']),old_read=count['read'],
            old_unobserved=count['unobserved'],old_unknown=count['unknown'],reference_same_path=count['same_path'],
            review='、'.join(QUESTION[k]for k in need['issues'].split()),next_action=action,model_release='withheld'))
    require(sum(totals.values())==stage_count()and len(bycase)==25,'review delta')
    summary=dict(cases=len(HOLD),files=sum(totals.values()),old=dict(totals),issues=dict(issues),
        cases_observed=sum(bool(r['old_read']) for r in bycase),
        cases_only_unobserved=[r['a_id'] for r in bycase if r['old_unobserved']==r['files']],
        cases_unknown=sum(bool(r['old_unknown'])for r in bycase),
        reference_same_path=sum(r['reference_same_path'] for r in bycase),
        released=0,changed_eligibility=0)
    return {'visibility-scope.csv':table(matrix),'visibility-hold.csv':table(bycase),'visibility.json':encoded(summary)}

def stage_count():return load(OUT/'P5.43/review.json')['unresolved_files']

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    opt=p.parse_args()
    require(not opt.create or opt.private,'need both input inventories')
    rows=inspect() if opt.private else load(DEST/'visibility-scope.csv')
    output(48,render(rows),opt.create)
    print(load(DEST/'visibility.json'))
