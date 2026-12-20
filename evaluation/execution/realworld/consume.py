"""Run only frozen ordinary public controls in a private, offline, disposable workspace."""
from source_records import *
from concurrent.futures import ThreadPoolExecutor
import datetime, tempfile, re
import ordinary as app
import followup as f
import legacy_build as vintage
import reader, measure
from projects import check_graph
from field_probe import probe,normal,environment,extract,OBS
import dataset

RUNS=STORE_ROOT/'consumer'
TBL=measure.STORE_RESULTS
TRIALS={(x['a_id'],x['side']):x for x in load(TBL/'endpoints.csv')}
ACCESS=keyed(TBL/'effective.csv')
PROTOCOL='miragent-ordinary-v1'
REFERENCE='acceptance-01'
def source(i,q):
    if q['step']=='primary':
        body=normal.collect(i)['public']
        require(all(r['client_sha256']==sha(body)and r['miri']=='pass' for r in OBS[i]),'unknown ordinary client')
    elif q['step'].startswith('client-'):
        body=app.validated_client(i,measure.CONTROLS[q['step'][-2:]][i])
    else:
        body,_=f.positive(i)
    require(sha(body)==q['client']==ACCESS[i]['client_sha256'] and
            body.startswith(b'#![forbid(unsafe_code)]')and not any(sig in body for sig in normal.SENSITIVE),
            'unbound program')
    return body

def setup(root,i,s,p,h,q,profiles):
    tree=extract(p,h,root/'subject')
    require(fingerprint(tree)==PINS[i,s]['source_tree']and h==q['archive']==PINS[i,s]['archive_sha256'],
            'wrong source')
    src=source(i,q)
    flags=[]
    rustflags=None
    target='src/main.rs'
    if q['step'].startswith('client-'):
        plan=measure.CONTROLS[q['step'][-2:]][i]
        manifest,lock,rustflags=app.configure(root,i,s,p,h,tree,plan)
        if plan['adapter']:
            manifest+=('\n[features]\n'+plan['adapter']+'=[]\n').encode()
        if q['adapter']:
            require(s=='reference'and q['adapter']==plan['adapter'],'unregistered client adapter')
            flags+=['--features',q['adapter']]
    else:
        manifest,lock=f.configure(root,i,s,p,h,profiles)
        if q['step']=='targeted':
            require(i in f.SELECT,'unregistered explicit program')
            target='src/bin/control_public.rs'
            flags+=['--bin','control_public']
    require(sha(lock)==q['lock'] and (sha(manifest)==q['manifest'] if q['manifest']
            else manifest==original_bytes(WORK/i/s/'Cargo.toml')),'changed ordinary profile')
    lib=root/'client'
    (lib/target).parent.mkdir(parents=True)
    files={'Cargo.toml':manifest,'Cargo.lock':lock,target:src}
    for name,b in files.items():
        (lib/name).write_bytes(b)
    return tree,files,flags,rustflags

def classify(log,expected):
    for k in ('metadata','run'):
        if log[k]['code'] is None:
            return 'timeout'
        if log[k]['code']!=0:
            return 'dependency_blocked' if k=='metadata' else 'build_or_run_blocked'
    return 'match' if log['run']['stdout']==expected else 'output_changed'

def identity(i,s,q):
    return dict(a_id=i,side=s,protocol=PROTOCOL,selected=q['receipt'],pair_proof=q['pair_proof'],
             archive=q['archive'],client=q['client'],lock=q['lock'],environment=q['environment'],
             expected_native=q['observed'],profile=q['profile'])

def readback(base,i,s):
    q=TRIALS[i,s]
    dest=base/i/s
    raw=original_bytes(dest/'result.json')
    obj=json.loads(raw)
    info=identity(i,s,q)
    logs=obj['logs']
    require(set(logs)==({'metadata','run'} if logs['metadata']['code']==0 else {'metadata'}),
            'missing consumption step')
    require(raw==encoded(obj)and obj['input']==info and obj['result']==classify(logs,q['observed']),
            'different trial result')
    for key,record in logs.items():
        for stream in ('stdout','stderr'):
            require(sha(original_bytes(dest/(key+'.'+stream)))==record[stream],'changed consumption receipt')
    return dict(**info,at=obj['at'],outcome=obj['result'],observed=logs.get('run',{}).get('stdout',''),receipt=sha(raw))

def consume(base,i,s,p,h,profiles):
    q=TRIALS[i,s]
    dest=base/i/s
    require(dest.resolve()==dest and RUNS in dest.parents and not dest.is_symlink(),'untrusted output')
    if dest.exists():
        return readback(base,i,s)
    env=normal.ALT[2] if normal.ALT else ENV
    require(env==q['environment'],'different compiler')
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory()as td,tempfile.TemporaryDirectory(dir=dest.parent)as stage:
        out=Path(stage)/'logs'
        out.mkdir()
        root=Path(td).resolve()
        tree,inputs,flags,rustflags=setup(root,i,s,p,h,q,profiles)
        logs={}
        features=flags if '--features'in flags else []
        ret,raw=f.runstep(root,out,'metadata',['metadata','--format-version','1','--filter-platform',HOST,*features],logs)
        if ret==0:
            if q['step']=='primary':
                graph,_=check_graph(TASKS[i],s,root,json.loads(raw))
                require(fingerprint(graph)==q['graph'],'primary graph changed')
            else:
                require(f.resolve(root,i,s,raw)==q['graph'],'selected graph changed')
            f.runstep(root,out,'run',['run','--quiet',*flags],logs,rustflags)
        require(all(original_bytes(root/'client'/n)==v for n,v in inputs.items())and
                all(sha(original_bytes(root/'subject'/n))==v for n,v in tree.items()),'source changed')
        result=dict(input=identity(i,s,q),logs=logs,result=classify(logs,q['observed']),
                    at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        (out/'result.json').write_bytes(encoded(result))
        require(not dest.exists(),'concurrent execution')
        out.rename(dest)
    return readback(base,i,s)

def launch(ids,run,jobs):
    os.umask(0o077)
    require(probe()==load(MAC/'environment.json')and normal.ALT is None,'different environment')
    require(re.fullmatch('[a-z][a-z0-9-]{0,47}',run) and ids and len(ids)==len(set(ids)) and
            set(ids)<=set(ACCESS),'invalid run or original id')
    measure.verify()
    base=RUNS/run
    require(base.resolve()==base and STORE in base.parents,'untrusted output root')
    selection=dict(run=run,ids=ids,protocol=PROTOCOL,selection=fingerprint([ACCESS[i]for i in ids]))
    plan=base/'index.json'
    compare({plan:encoded(selection)},not plan.exists())
    pending={i for i in ids if any(not (base/i/s/'result.json').is_file() for s in SIDES)}
    profiles=f.historical_profiles() if pending&set(f.ORIGINAL) else {}
    env_groups=defaultdict(list)
    for i in ids:
        env_groups[TRIALS[i,'old']['environment']].append(i)
    def runpair(i):
        r=[consume(base,i,s,p,h,profiles) for s,p,h in archives(TASKS[i])]
        print(i,ACCESS[i]['selected_profile'],*(v['outcome']for v in r),flush=True)
        return r
    result=[]
    for env,members in env_groups.items():
        try:
            if env==fingerprint(f.ALT_ENV):
                f.use_compat(STORE_ROOT/'compat/native-2025/bin')
            elif env==vintage.COMBINED:
                vintage.configure()
                normal.ALT=(vintage.BIN,vintage.LLD_HOME,vintage.COMBINED)
            else:
                require(env==ENV,'unknown host')
            with ThreadPoolExecutor(max_workers=jobs)as pool:
                result.extend(q for pair in pool.map(runpair,members) for q in pair)
        finally:
            normal.ALT=None
    rows=[readback(base,i,s)for i in ids for s in SIDES]
    require(digest_rows(result)==digest_rows(rows),'read-back mismatch')
    report=dict(run=run,cases=len(ids),endpoints=len(rows),results=dict(Counter(r['outcome']for r in rows)),
        matching_pairs=sum(all(r['outcome']=='match'for r in rows if r['a_id']==i)for i in ids),
        method_runs=0,repair_metric=None)
    compare({base/'observations.csv':table(rows),base/'summary.json':encoded(report)},not (base/'summary.json').exists())
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',required=True,help='a new private run label or an existing label to resume')
    case=p.add_mutually_exclusive_group(required=True)
    case.add_argument('--id',nargs='+',choices=sorted(ACCESS))
    case.add_argument('--all',action='store_true')
    p.add_argument('--jobs',type=int,default=3,choices=(1,2,3,4))
    p.add_argument('--events',type=Path,help='use the same local incident log as dataset.py')
    p.add_argument('--observations',type=Path,help='new destination for the non-source CSV')
    a=p.parse_args()
    active,_=dataset.active_rows(ledger=a.events)
    allowed={r['a_id']:r for r in active}
    chosen=list(allowed) if a.all else a.id
    require(chosen and set(chosen)<=set(allowed),'withdrawn or unavailable case')
    for i in chosen:
        z=allowed[i]['normal']
        require(z['pair_proof']==ACCESS[i]['pair_proof'] and
                all(z['endpoints'][s]['selected']==TRIALS[i,s]['receipt']for s in SIDES),
                'different ordinary profile')
    if a.observations is not None:
        require(a.observations.suffix=='.csv' and not a.observations.exists() and
                (ROOT/'releases')not in a.observations.resolve().parents,'choose a new CSV outside the release')
    stats=launch(chosen,a.run,a.jobs)
    if a.observations is not None:
        value=original_bytes(RUNS/a.run/'observations.csv')
        report=dataset.compare_observations([allowed[i]for i in chosen],dataset.parse_table(value))
        require(report['matching_pairs']==stats['matching_pairs'],'unexpected comparison result')
        dataset.output_new(a.observations,lambda dest:dest.write_bytes(value))
    print(json.dumps(stats,sort_keys=True))
    sys.exit(0 if stats['matching_pairs']==stats['cases'] else 2)
