"""Check redacted receipts. No test code is run by this script."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

P=Path(__file__).resolve().parent
EX=P.parents[2]
E=EX.parent
ROOT=E.parent
NEXT=EX/'next'
PREV=NEXT/'remaining/coverage'
BASE=ROOT.parent/'Miragent-A120-private'
PRIVATE=BASE/'p59-coverage'
CLIENTS=('A-092','A-100','A-110','A-112')
KEYS=('a_id','case_id','archive_sha256','features','lib_sha256','lock_sha256',
      'manifest_sha256','side','subject_sha256','version')
RUNNER='290036ad7ed9d337518edba6ebf6ca351ae979a17484d7464e820d84ac5f1aa9'
ORIGINAL='06ca4cfc38fd911c7f9c4a994336d902a234ff83d4522852ec70da26031ddb51'


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(x):
    return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()


def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode()


def csv_data(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def table(rows):
    s=io.StringIO()
    w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode('utf-8-sig')


def prior():
    b=(PREV/'receipts.json').read_bytes()
    need(sha(b)==ORIGINAL,'P5.4 release pairing changed')
    return json.loads(b)[0]


def short(row):
    return dict(sha256=sha(canonical(row)),timing_ms=[x['elapsed_ms'] for x in row['phases']])


def capture(folder):
    files=[(folder/f'round{k}.json').read_bytes() for k in (1,2)]
    reports=[json.loads(b) for b in files]
    old=prior()
    need(sha((folder/'execute.py').read_bytes())==RUNNER,'runner changed')
    result=[]
    for rep in reports:
        need(rep['role']=='private_regression' and len(rep['rows'])==8,'private scope')
        for col in ('tools','profile','offline','seed','flags','approved','target_runs'):
            need(rep[col]==old[col],'different environment')
    for a,b in zip(*[x['rows'] for x in reports]):
        i=a['a_id']
        need(i in CLIENTS,'out of scope')
        need(sha((folder/(i+'.rs')).read_bytes())==a['control_sha256'],'different client')
        runs=[short(a),short(b)]
        for x in (a,b):
            for phase in x['phases']:
                del phase['elapsed_ms']
        need(a==b,'repeat disagreement')
        result.append(dict(**{k:a[k] for k in KEYS},runs=runs,matched=a['matched'],
               scenario_id=a['scenario_id'],control_sha256=a['control_sha256'],
               phases=[{k:q[k] for k in ('stage','exit_code','warnings')} for q in a['phases']],
               normalized_sha256=sha(canonical(a))))
    return dict(role='private_regression',scope='ordinary single-thread client only',
                tools=old['tools'],profile='dev',offline=True,seed='default',flags=[],
                approved=False,target_runs=0,runner_sha256=RUNNER,trial_files=list(map(sha,files)),rows=result)


def validate(r):
    base=prior()
    need(r['role']=='private_regression' and r['runner_sha256']==RUNNER,'unknown source')
    need(r['approved'] is False and r['target_runs']==0 and r['offline'] is True,'authority')
    need(all(r[k]==base[k] for k in ('tools','profile','seed','flags')),'environment mismatch')
    need(len(r['rows'])==len(base['rows'])==8 and len(set(r['trial_files']))==2,'scope')
    expected=[(i,s) for i in CLIENTS for s in ('old','reference')]
    need([(x['a_id'],x['side']) for x in r['rows']]==expected,'endpoint order')
    tests={}
    prior_tests={x['control_sha256'] for x in base['rows']}
    for x,y in zip(r['rows'],base['rows']):
        i=x['a_id']
        need(all(y[k]==x[k] for k in KEYS),'source or lock mismatch')
        need(x['scenario_id']==i+'-P59-R' and x['matched'] is True,'result')
        need(x['control_sha256'] not in prior_tests and
             tests.setdefault(i,x['control_sha256'])==x['control_sha256'],'client overlap')
        need(len(x['runs'])==2 and len(x['phases'])==3,'incomplete receipt')
        for a in x['runs']:
            need(len(a['timing_ms'])==3 and all(type(y)==int and y>=0 for y in a['timing_ms']),'duration')
        need([t['stage'] for t in x['phases']]==['metadata','check','miri'] and
             all(t['exit_code']==0 for t in x['phases']),'phase failure')
    need(len(set(tests.values()))==4,'control sharing')
    hashes=[a['sha256'] for x in r['rows'] for a in x['runs']]
    need(len(set(hashes))==16 and all(re.fullmatch('[0-9a-f]{64}',h) for h in hashes),'reused receipt')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    out=P/'receipts.json'
    rec=capture(PRIVATE) if args.create or args.private else json.loads(out.read_bytes())
    validate(rec)
    scenarios=[dict(a_id=i,scenario_id=i+'-P59-R',role='private_regression',
                    configurations='dev',observations='matched',evidence='receipts.json') for i in CLIENTS]
    for path,buf in [(out,encoded(rec)),(P/'new_scenarios.csv',table(scenarios))]:
        if args.create:
            with path.open('xb') as f:f.write(buf)
        need(path.read_bytes()==buf,'saved records changed')
    print('4 ordinary private regressions, 8 matched endpoints in each of two runs.')


if __name__=='__main__':
    main()
