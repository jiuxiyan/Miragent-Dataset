"""Retain raw equality and separately report a byte-exact, independently replicated driver prefix."""
from core import *
import argparse, subprocess,tempfile
from catalog import probe
from itertools import product
from linked_checks import D,L,OBS

PREFIX='395a924e2d900bc7b0b6d6c8d6f5f4b1f4aea01f2f6c01269e0df95092b6c901'
CODE=b'fn main(){println!("scope-check");}\n'
ANSWER=b'scope-check\n'

def experiment():
    from locked import BINS
    require(probe()==load(MAC/'environment.json'),'different environment')
    output=[]
    warning=None
    for rustc,miri in product((False,True),repeat=2):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            c=root/'client'
            (c/'src').mkdir(parents=True)
            (c/'src/main.rs').write_bytes(CODE)
            (c/'Cargo.toml').write_text('[package]\nname="scope_probe"\nversion="0.0.0"\nedition="2021"\n[workspace]\n')
            env={'HOME':td,'PATH':str(BINS)+':/usr/bin:/bin:/usr/sbin:/sbin','RUSTUP_TOOLCHAIN':'nightly',
                 'CARGO_NET_OFFLINE':'true','CARGO_HOME':str(root/'cargo'),
                 'MIRI_SYSROOT':str(Path.home()/'Library/Caches/org.rust-lang.miri')}
            if rustc:env['RUSTC']=str(BINS/'rustc')
            if miri:env['MIRI']=str(BINS/'miri')
            r=subprocess.run([str(BINS/'cargo'),'miri','run','--quiet','--offline'],cwd=c,capture_output=True,env=env,timeout=90)
            require(r.returncode==0 and not r.stderr and r.stdout.endswith(ANSWER),'bad probe output')
            prefix=r.stdout[:-len(ANSWER)]
            if rustc and not miri:
                require(len(prefix)==113 and sha(prefix)==PREFIX,'different diagnostic')
                warning=prefix
            else:require(not prefix,'additional driver text')
            output.append(dict(rustc=rustc,miri=miri,stdout=sha(r.stdout),prefix=sha(prefix),length=len(prefix)))
    return warning,dict(source=sha(CODE),answer=sha(ANSWER),matrix=output)

def reconcile(warning):
    rows=load(L/'locked-records.csv')
    old=defaultdict(set)
    for r in OBS:
        if r['miri']!='pass':continue
        p=PRIVATE/'normal'/r['run']/r['a_id']/r['side']/(r['role']+'-miri.stdout')
        require(p.resolve()==p and sha(p.read_bytes())==r['stdout_sha256'],'primary observation changed')
        old[r['a_id'],r['side'],r['role'],r['client_sha256']].add(p.read_bytes())
    proof=[]
    for r in rows:
        raw,=old[r['a_id'],r['side'],r['role'],r['client_sha256']]
        mark='no_output'
        if r['miri']=='pass':
            p=D/'observations'/r['view']/r['run']/(r['role']+'-miri.stdout')
            require(p.resolve()==p and sha(p.read_bytes())==r['output_sha256'],'normal observation changed')
            value=p.read_bytes()
            if raw==value:mark='exact'
            elif value and not value.startswith(warning) and raw==warning+value:mark='exact_after_verified_prefix'
            else:mark='remaining_difference'
        proof.append(dict(a_id=r['a_id'],view=r['view'],side=r['side'],role=r['role'],run=r['run'],
            before=sha(raw),now=r['output_sha256'],status=mark))
    return proof

def render(probe_report,proof):
    r=probe_report
    require(r['source']==sha(CODE) and r['answer']==sha(ANSWER) and len(r['matrix'])==4 and
            {(v['rustc'],v['miri'])for v in r['matrix']}==set(product((False,True),repeat=2)),
            'driver probe coverage')
    for entry in r['matrix']:
        flagged=entry['rustc'] and not entry['miri']
        require(entry['length']==(113 if flagged else 0) and entry['prefix']==(PREFIX if flagged else EMPTY)
               and (entry['stdout']==sha(ANSWER))!=flagged,'inconsistent control observation')
    rows=load(L/'locked-records.csv')
    require(len(rows)==len(proof),'observation coverage')
    for item,raw in zip(proof,rows):
        require(all(item[k]==raw[k] for k in ('a_id','side','view','role','run')) and
          item['now']==raw['output_sha256'] and (item['status']=='no_output')==(raw['miri']!='pass')
          and (item['status']=='exact')==(item['before']==item['now']) and
          item['before'] in {q['stdout_sha256']for q in OBS if q['a_id']==raw['a_id'] and
            q['side']==raw['side'] and q['role']==raw['role'] and q['client_sha256']==raw['client_sha256']},
          'unverified observation comparison')
    bycase=[]
    for link in load(L/'linked-result.csv'):
        i=link['a_id']
        values=[r for r in proof if r['a_id']==i]
        counts=Counter(x['status'] for x in values)
        status=('metadata_only' if not values else 'unresolved' if counts['remaining_difference'] else
            'incomplete' if counts['no_output'] or link['both_sides']!='True' else 'matched_program_output')
        bycase.append(dict(a_id=i,raw_comparison=link['result'],exact=counts['exact'],
            prefix_only=counts['exact_after_verified_prefix'],no_output=counts['no_output'],
            different=counts['remaining_difference'],rechecked=status,formal_credit=0))
    tally=dict(raw_status=dict(Counter(r['status']for r in proof)),cases=dict(Counter(r['rechecked']for r in bycase)),
           prefix_only_cases=sorted(r['a_id'] for r in bycase if r['prefix_only']),dataset_probe_runs=0)
    return {'driver-probe.json':encoded(probe_report),'output-diff.csv':table(proof),
            'output-cases.csv':table(bycase),'output-summary.json':encoded(tally)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'a fresh control is required')
    if a.private:
        prefix,r=experiment()
        proof=reconcile(prefix)
    else:r,proof=load(L/'driver-probe.json'),load(L/'output-diff.csv')
    output(44,render(r,proof),a.create)
    print(load(L/'output-summary.json'))
