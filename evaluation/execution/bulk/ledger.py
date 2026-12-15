"""P5.11–24. Check the unchanged schedule, group scope and current execution ledger."""
import argparse
from collections import Counter
from pathlib import Path
import sys

B = Path(__file__).resolve().parent
EX = B.parent
sys.path.insert(0, str(EX/'admission'))
from common import IDS, keyed, load, table, require, sha, encoded

V3 = EX/'admission/v1-candidate.3'
BASE = '93a0520191f76d3c94fd9d6c68b15dda6be94267'
PHASE = {14:'pilot/q1-1',15:'pilot',16:'q2',17:'q3a',18:'q3b',19:'q4',20:'q5',21:'q6',22:'q7'}


def start():
    q = keyed(B/'queue.csv', ids=IDS)
    groups = keyed(B/'group-review.csv','isolation_group')
    batches = keyed(B/'batches.csv','batch')
    hist = keyed(B/'history/evidence.csv',ids=IDS)
    tasks = keyed(V3/'tasks.csv',ids=IDS)
    roster = keyed(EX/'admission/extension/roster.csv',ids=IDS)
    links = keyed(EX/'admission/extension/groups.csv','isolation_group',set(groups))
    require(len(groups)==109 and len(batches)==30 and list(q)[:2]==['A-119','A-062'], 'schedule')
    require([i for b in batches.values() for i in b['members'].split()]==list(q), 'batch order')
    require(sorted(i for g in groups.values() for i in g['members'].split())==sorted(IDS), 'partition')
    for i,r in q.items():
        t = tasks[i]
        g = r['isolation_group']
        require(all(t[k]==r[k]==roster[i][k] for k in ('track','isolation_group'))
                and i in groups[g]['members'].split() and t['status']==r['base_status']==roster[i]['status']
                and t['decision']==r['base_decision']=='hold' and not t['task_id']
                and t['has_legal_pair']==r['public_pair'] and r['known_target_scenarios']==roster[i]['known_targets']
                and r['source_batch']==roster[i]['source_batch'] and r['family']==roster[i]['family']
                and r['stage']==batches[r['batch']]['stage'] and i in batches[r['batch']]['members'].split()
                and hist[i]['tuning']=='unknown', 'baseline drift '+i)
    main = {r['isolation_group'] for r in q.values() if r['pool']=='主攻'}
    rows = []
    for g,x in groups.items():
        members = x['members'].split()
        require(x['members']==links[g]['members'] and len(members)==int(x['member_count'])
                and (g in main)==(x['usage_scope']=='主攻组'), 'group scope')
        rows.append(dict(isolation_group=g,members=x['members'],main=int(g in main),usage='unknown',
                         cleared='no',reviewer_authority='unconfirmed',
                         evidence=' '.join('history/evidence.csv#'+i for i in members),
                         owner='研究与方法负责人',next_step='核全组使用时期、用途和例外，核独立复核资格'))
    cover = {i for g in main for i in groups[g]['members'].split()}
    require(len(main)==40 and len(cover)==44 and cover-set(list(q)[:40])==
            {'A-010','A-015','A-058','A-067'}, 'main group inclusion')
    return q,rows,cover


def build(n):
    q,groups,cover = start()
    notes = {}
    for k,part in PHASE.items():
        if k>n:
            continue
        p = B/part/'findings.csv'
        if k==14 and not p.is_file():
            p=B/'pilot/findings.csv'
        cases={i for i,r in q.items() if r['stage']=='P5.'+str(k)}
        data=keyed(p)
        require(cases<=set(data) and (k<=15 or cases==set(data)), 'finding scope '+part)
        for i in cases:
            row=data[i]
            require(all(row[f].strip() for f in ('checked','finding','primary_gap','next_step')), 'empty finding '+i)
            notes[i]=(str(p.relative_to(B)),row)
    ledger=[]
    for i,r in q.items():
        path,detail=notes.get(i,('history/evidence.csv',{}))
        ledger.append(dict(a_id=i,batch=r['batch'],scheduled=r['stage'],track=r['track'],
             isolation_group=r['isolation_group'],main_usage_check=int(i in cover),method_tuning='unknown',
             baseline=r['base_status'],checkpoint='P5.'+str(n),technical_review='checked' if i in notes else 'pending',
             evidence=path+'#'+i,primary_gap=detail.get('primary_gap','按排程查证，历史用途未确认'),
             next_step=detail.get('next_step',r['next_evidence']),signoff='none',decision='hold'))
    base = [B/x for x in ('queue.csv','group-review.csv','batches.csv','REVIEW.md')]+[
        EX/'P5-BULK.md',EX/'admission/extension/roster.csv',EX/'admission/extension/groups.csv',
        V3/'tasks.csv', V3/'gates.csv', V3/'scenarios.csv',V3/'held.csv']
    return {B/'groups.csv':table(groups),B/'STATUS.csv':table(ledger),
            B/'baseline.json':encoded(dict(commit=BASE,ids=len(q),groups=len(groups),main_usage=len(cover),
                            sha256={str(p.relative_to(EX)):sha(p.read_bytes()) for p in base}))}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--stage',type=int,choices=range(11,25))
    p.add_argument('--write',action='store_true')
    a=p.parse_args()
    n=a.stage or int(load(B/'STATUS.csv')[0]['checkpoint'].split('.')[1])
    for f,b in build(n).items():
        if a.write and (f.name=='STATUS.csv' or not f.exists()):
            f.write_bytes(b)
        require(f.read_bytes()==b, 'stale file '+f.name)
    print('P5.'+str(n), dict(Counter(r['technical_review'] for r in load(B/'STATUS.csv'))))
