"""Shared A120 identity and non-overwriting output checks. Historical rows never confer approval."""
from pathlib import Path
from collections import Counter,defaultdict
import argparse,sys,os,hashlib,re,json,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'continuation'))
from core import (EX,MAC,OUT,STORE,PRIVATE,CONTROL,IDS,DEC,GROUPS,V5,V4,SCOPE,ROSTER,OLD,TASKS,EMPTY,
    require,compare,load,keyed,table,encoded,fingerprint,sha,blob,original)
from intake import scan,RECORDS
from rolling import live,independent
DATA=STORE/'accession'
PRIOR=OUT/'P5.48'
BASE=keyed(PRIOR/'final.csv',ids=IDS)
PLAN=keyed(EX/'P5.49-P5.58-QUEUE.csv','原编号',ids=IDS)
SOURCES=keyed(EX/'P5.49-P5.58-SOURCES.csv','采集批次')
def cohort(n):
    return [i for i,r in PLAN.items()if r['主阶段']=='P5.'+str(n)]
def out(n):return HERE/('P5.'+str(n))
def initial_checks():
    require([len(cohort(i))for i in range(50,58)]==[4,9,10,17,33,17,24,6]and
            len({r['主批次']for r in PLAN.values()})==33,'invalid schedule')
    require(len(SOURCES)==48 and Counter(i for r in SOURCES.values()for i in r['运行题编号'].split())==
            Counter(IDS-set(cohort(50))),'source assignment')
    for i,t in PLAN.items():
        b=BASE[i]
        require(t['隔离组']==b['group'] and t['采集批次']==b['source_batch']and
                t['计划状态']=='排程已确认'and t['主阶段']=='P5.'+t['主批次'][:2]and
                set(b['group_members'].split())=={i,*t['同组其他编号'].split()} and
                (i in cohort(50)or i in SOURCES[b['source_batch']]['运行题编号'].split()),'assignment mismatch')
def save(n,byname,create):
    initial_checks()
    require(all(Path(k).name==k and k not in {'.','..'}for k in byname),'invalid output')
    compare({out(n)/k:data for k,data in byname.items()},create)
def original_bytes(f):
    require(f.resolve()==f and f.is_file(),'redirection or missing original')
    return f.read_bytes()
def flags():
    p=argparse.ArgumentParser()
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'controlled evidence required')
    return a
def view(n,name):return load(out(n)/name)
def baseline_report():
    r=scan()
    by=keyed(r['rows'],ids=IDS)
    require(r['scope']==SCOPE and r['catalog_sha256']==load(V5/'summary.json')['catalog']and
            all(d['scope_sha256']==DEC[i]['scope_sha256'] and d['technical']==(BASE[i]['technical']=='True')
               for i,d in by.items()),'changed intake requires current independent review')
    return r
def state(i):return PLAN[i]['主批次']
def ask(i):return PLAN[i]['本题优先核查']
def batch(i):return BASE[i]['source_batch']
def blocked(n,ids):
    return dict(phase='P5.'+str(n),cases=len(ids),ready=0,delivered=0,approved=0,added=0,revised=0,
         removed=0,net=0,active_frozen=0,gap_to_114=114,gap_to_120=120)
