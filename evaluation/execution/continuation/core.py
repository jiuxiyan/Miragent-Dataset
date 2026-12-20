"""Data access for the P5.39–48 review. Never opens any original executable as a program."""
from pathlib import Path
from collections import Counter, defaultdict
import sys, re
OUT = Path(__file__).resolve().parent
EX = OUT.parent
MAC = EX / 'macos'
sys.path.insert(0, str(MAC))
from catalog import (IDS, STORE, PRIVATE, V4, SCOPE, compare, load, keyed, fingerprint,
                     sha, table, require, encoded)
V5 = MAC / 'v1-candidate.5'
CUT = MAC / 'batches/P5.36/revisit.csv'
SCHEDULE = EX / 'P5.39-P5.48-QUEUE.csv'
CONTROL = STORE / 'continuation'
ROSTER = keyed(SCHEDULE, ids=IDS)
OLD = keyed(CUT, ids=IDS)
DEC = keyed(V5 / 'decisions.csv', ids=IDS)
GROUPS = keyed(MAC / 'reconciliation/groups.csv','group')
TASKS = keyed(V4 / 'tasks.csv',ids=IDS)
EMPTY = sha(b'')

def original(i):
    require(i in IDS,'invalid original ID')
    p = STORE / 'cases' / i / 'index.json'
    require(p.is_file() and p.resolve() == p,'missing or redirected index')
    ix = load(p)
    require(ix['case_id']==TASKS[i]['case_id'] and ix['source_sha256']==TASKS[i]['source_sha256']
            and ix['reference_sha256']==TASKS[i]['reference_sha256'], 'different source identity '+i)
    return ix

def blob(h):
    require(re.fullmatch('[0-9a-f]{64}',h),'bad hash')
    path=STORE / 'objects' / h[:2] / h
    require(path.is_file() and path.resolve()==path,'missing or indirect archive object')
    data=path.read_bytes()
    require(sha(data)==h,'changed archive object')
    return data

def members(phase):
    return [i for i,r in ROSTER.items() if r['phase']==f'P5.{phase}']

def root_check():
    require(len(GROUPS)==109 and Counter(i for r in GROUPS.values() for i in r['members'].split())==Counter(IDS),
            'incomplete group coverage')
    sizes = Counter(v['batch'] for v in ROSTER.values())
    require(len(sizes)==31 and all(2<=n<=5 for n in sizes.values()) and
            [len(members(p)) for p in range(40,48)]==[4,8,18,24,32,15,13,6], 'batch coverage')
    for i,r in ROSTER.items():
        d=DEC[i]
        v=OLD[i]
        g=GROUPS[r['isolation_group']]
        require(set(g['members'].split())==set([i]+r['also_check_usage'].split()) and
                r['isolation_group']==v['group']==d['isolation_group']==TASKS[i]['isolation_group']
                and r['track']==v['track']==d['track'] and r['v5_technical']==v['technical']==d['technical']
                and r['v5_primary_gap']==v['primary_issue'] and r['prior_cohort']==v['prior_cohort']
                and d['scope_sha256']==v['scope_sha256'] and d['decision']=='hold' and d['signed']=='False',
                'baseline mismatch '+i)
    return {p.name:sha(p.read_bytes()) for p in [SCHEDULE,CUT,V5/'digests.json',MAC/'reconciliation/groups.csv']}

def output(stage,files,create):
    root_check()
    dest=OUT / ('P5.'+str(stage))
    compare({dest/name:data for name,data in files.items()},create)

if __name__=='__main__':
    print(root_check())
