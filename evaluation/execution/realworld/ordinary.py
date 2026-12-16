"""Fixed, positive-only paired API observations for the check-only remainder."""
from source_records import *
import datetime, tempfile,re
from concurrent.futures import ThreadPoolExecutor
import reader
import followup as f
import legacy_build as vintage
from field_probe import normal,environment,extract,probe
from enrol import admitted

STAGE=ROOT/'P5.71'
CONSUMPTION=STORE_ROOT/'ordinary'
INPUTS=STORE_ROOT/'controls'
INITIAL=keyed(STAGE/'controls-01.csv')
EXPECTED={'normal','limited','prior_public_adapter'}
def plans():
    configs=sorted(STAGE.glob('controls-??.csv'))
    result={}
    for n,p in enumerate(configs,1):
        run=f'{n:02d}'
        require(p.name==f'controls-{run}.csv','round sequence')
        result[run]=keyed(p)
    return result

def planned():
    names={r['a_id']for r in admitted(114) if r['endpoints']['old']['mode']=='check' and
           (r['a_id'] not in f.RETRY or r['a_id'] in f.CHECK_ONLY)}
    require(set(INITIAL)==names,'gap in client coverage')
    for round_,records in plans().items():
        for i,q in records.items():
            orig=INITIAL[i]
            require(q['a_id']==i and q['round']==round_ and q['coverage']in EXPECTED and q['purpose']
                    and reader.is_digest(q['client'])and reader.is_digest(q['expected']) and
                    re.fullmatch('[a-z_]*',q['adapter']) and q['profile']==('historical_llvm' if i in vintage.CASES else
                    'registry_release'if i in f.CHECK_ONLY else 'main'),'unknown client')
            require(all(q[k]==orig[k]for k in ('a_id','profile','expected','purpose','coverage')),'expectation changed')
    return names

def validated_client(i,q):
    code=original_bytes(INPUTS/q['round']/i/'public.rs')
    require(code.startswith(b'#![forbid(unsafe_code)]')and sha(code)==q['client'] and b'println!'in code and
            not any(k in code for k in (*normal.SENSITIVE,b'unsafe ',b'unsafe{',b'extern crate',b'std::env',
                                        b'include_bytes!',b'#[path',b'open(')),'unrecognized normal control '+i)
    if q['coverage']=='prior_public_adapter':
        require(sha(normal.collect(i)['public'])==q['client'] and
                len({(r['run'],r['side'])for r in f.OBS[i] if r['miri']==r['compile']=='pass'
                     and r['client_sha256']==q['client']})==4,'unsigned adaptation')
    return code

def profile(i,s):
    if i in vintage.CASES:
        return vintage.verify_one(i,s,True)
    if i in f.CHECK_ONLY:
        return f.verify_one(i,s)
    return f.read_trial(i,s)

def box_enabled(i,q):
    return i=='A-093' and int(q['round'])>=2

def configure(root,i,s,path,h,tree,q):
    if i in vintage.CASES:
        spec=vintage.BASE/('dated-box' if box_enabled(i,q) else 'dated-locks')/i/s
        body,lock=(original_bytes(spec/k)for k in ('Cargo.toml','Cargo.lock'))
        regs=[v for v in vintage.tomllib.loads(lock.decode())['package'] if 'source'in v]
        reg=root/'registry'
        for name in sorted({v['name'] for v in regs}):
            vintage.dated(name,reg,False)
        for p in regs:
            vintage.store_package(p,reg,False)
        require(sha(lock)==load(spec/'selection.json')['lock'],'changed dated lock')
        if box_enabled(i,q):
            base=original_bytes(vintage.BASE/'dated-locks'/i/s/'Cargo.toml')
            require(body==base.replace(b'features=[]',b'features=["box","default_allocator"]'),
                    'wrong additional features')
        (root/'cargo').mkdir()
        (root/'cargo/config').write_bytes(vintage.local_config(reg))
        ld=vintage.LLD_HOME/'lib/rustlib'/HOST/'bin'
        require(all(sha(original_bytes(ld/k))==v for k,v in vintage.LINKERS.items()),'different linker')
        return body,lock,'-C link-arg=-fuse-ld='+str(ld/'gcc-ld/ld64.lld')
    require(normal.ALT is None,'wrong toolchain')
    body,lock=f.configure(root,i,s,path,h,{})
    return body,lock,None

def verify_one(i,s,q):
    dest=CONSUMPTION/q['round']/i/s
    raw=original_bytes(dest/'result.json')
    d=json.loads(raw)
    row,logs=d['result'],d['logs']
    code=validated_client(i,q)
    a=profile(i,s)
    lock=load(vintage.BASE/'dated-box'/i/s/'selection.json')['lock'] if box_enabled(i,q) else (
        a['lock']if 'lock'in a else PINS[i,s]['lock_sha256'])
    require(a['outcome']=='check_pass' and row['parent']==a['receipt'] and
            raw==encoded(d) and row['a_id']==i and row['side']==s and row['round']==q['round'] and
            row['client']==sha(code) and row['expected']==q['expected'] and row['plan']==fingerprint(q) and
            row['archive']==PINS[i,s]['archive_sha256'] and row['environment']==a['environment'] and
            row['lock']==lock and
            row['manifest']==sha(original_bytes(dest/'Cargo.toml'))and
            row['adapter']==(q['adapter']if s=='reference' else ''),'unexpected positive observation')
    stages={'metadata'}
    if logs['metadata']['code']==0:
        require(reader.is_digest(row['resolved']),'incomplete dependency selection')
        stages.add('check')
        if logs['check']['code']==0:
            stages.add('run')
    require(set(logs)==stages and row['outcome']==f.result(logs,q['expected'])and
            row['observed']==logs.get('run',{}).get('stdout',''),'inconsistent outcome')
    for stage in stages:
        for stream in ('stdout','stderr'):
            require(sha(original_bytes(dest/(stage+'.'+stream)))==logs[stage][stream],'changed raw observation')
    return dict(**row,receipt=sha(raw))

def execute(i,s,path,h,q):
    dest=CONSUMPTION/q['round']/i/s
    require(dest.resolve()==dest and STORE in dest.parents and (i in vintage.CASES)==bool(normal.ALT),
            'wrong normal execution context')
    if dest.exists():
        return verify_one(i,s,q)
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    code=validated_client(i,q)
    a=profile(i,s)
    require(a['outcome']=='check_pass','no working build')
    if q['round']!='01':
        old=[r[i]for run,r in plans().items()if i in r and run<q['round']][-1]
        require(any(verify_one(i,k,old)['outcome']!='ordinary_match'for k in SIDES),
                'repeated successful control')
    with tempfile.TemporaryDirectory()as td,tempfile.TemporaryDirectory(dir=dest.parent)as scratch:
        root=Path(td).resolve()
        out=Path(scratch)/'receipt'
        out.mkdir(mode=0o700)
        lib=root/'client'
        (lib/'src').mkdir(parents=True)
        tree=extract(path,h,root/'subject')
        require(fingerprint(tree)==PINS[i,s]['source_tree'],'different source')
        body,lock,rustflags=configure(root,i,s,path,h,tree,q)
        if q['adapter']:
            body+=('\n[features]\n'+q['adapter']+'=[]\n').encode()
        active=q['adapter'] if s=='reference' else ''
        flags=['--features',active] if active else []
        inputs={'Cargo.lock':lock,'Cargo.toml':body,'src/main.rs':code}
        for k,b in inputs.items():
            (lib/k).write_bytes(b)
        (out/'Cargo.toml').write_bytes(body)
        logs={}
        rc,raw=f.runstep(root,out,'metadata',['metadata','--format-version','1','--filter-platform',HOST,*flags],logs)
        graph=''
        if not rc:
            graph=f.resolve(root,i,s,raw)
            rc,_=f.runstep(root,out,'check',['check','--quiet',*flags],logs,rustflags)
            if not rc:
                f.runstep(root,out,'run',['run','--quiet',*flags],logs,rustflags)
        require(all(original_bytes(lib/k)==b for k,b in inputs.items()) and
                all(sha(original_bytes(root/'subject'/k))==v for k,v in tree.items()),'inputs changed')
        row=dict(a_id=i,side=s,round=q['round'],client=sha(code),expected=q['expected'],profile='historical_llvm_box' if box_enabled(i,q) else q['profile'],
            adapter=active,archive=h,manifest=sha(body),lock=sha(lock),resolved=graph,parent=a['receipt'],
            plan=fingerprint(q),environment=a['environment'],observed=logs.get('run',{}).get('stdout',''),
            outcome=f.result(logs,q['expected']),at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        (out/'result.json').write_bytes(encoded(dict(result=row,logs=logs)))
        require(not dest.exists(),'concurrent execution')
        out.rename(dest)
    return verify_one(i,s,q)

def launch(run,legacy):
    os.umask(0o077)
    planned()
    require(probe()==load(MAC/'environment.json')and normal.ALT is None,'different platform')
    if legacy:
        vintage.configure()
        normal.ALT=(vintage.BIN,vintage.LLD_HOME,vintage.COMBINED)
    cohort={i:q for i,q in plans()[run].items() if (i in vintage.CASES)==legacy}
    def pair(i):
        out=[execute(i,s,path,h,cohort[i])for s,path,h in archives(TASKS[i])]
        print(i,*(x['outcome'] for x in out),flush=True)
    with ThreadPoolExecutor(max_workers=2 if legacy else 3)as pool:
        list(pool.map(pair,cohort))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--round',choices=list(plans()),required=True)
    ap.add_argument('--legacy',action='store_true')
    a=ap.parse_args()
    launch(a.round,a.legacy)
