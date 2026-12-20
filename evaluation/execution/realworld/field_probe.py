"""Fresh offline selections and sandboxed positive-only consumption. No archived inputs."""
import datetime, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from source_records import *
from catalog import probe
from projects import extract, environment, manifest
from recheck import replay
import normal

TRIALS = STORE_ROOT/'trials'
OBS = defaultdict(list)
for f in sorted(MAC.glob('batches/*/observations.csv')):
    for row in load(f):
        if row['role']=='public':
            OBS[row['a_id']].append(row)
EMPTY_CLIENT = b'#![forbid(unsafe_code)]\nfn main() {}\n'
BLANK = ('check',sha(EMPTY_CLIENT),'')
FLAGS = ['--offline','--locked','--quiet']

def selection(i):
    """Use the same unadapted ordinary client previously successful twice per side, or just check."""
    old=OLD[i]
    if (i in SCORES or i in BEHAVIOR or old['new_primary_public']!='matched' or
        old['new_primary_private']!='matched' or any(flag(old[k]) for k in ('adapted','narrow','disagreement_or_diagnostic'))):
        return BLANK
    rows=OBS[i]
    require(len(rows)==4 and {(r['side'],r['run']) for r in rows} ==
            {(s,v) for s in SIDES for v in {a['run']for a in rows}} and all(
            r['metadata']==r['compile']==r['miri']=='pass' and not flag(r['adapted']) for r in rows), 'prior role '+i)
    client,={r['client_sha256'] for r in rows}
    result,={r['stdout_sha256'] for r in rows}
    require(len(client)==len(result)==64, 'missing observation')
    return 'ordinary',client,result

def shape(i,side):
    mode,client,expected=selection(i)
    return dict(a_id=i,side=side,archive=PINS[i,side]['archive_sha256'],host=HOST,
                environment=ENV,mode=mode,client=client,expect=expected,
                selection=fingerprint(PINS[i,side]),protocol='offline-positive-1')

def checks(mode):
    return ['check'] if mode=='check' else ['build','run']

def observation(info, logs):
    name=info['mode']
    for stage in checks(name):
        r=logs[stage]
        if r['timeout']:
            return stage+'_timeout'
        if r['code']!=0:
            return stage+'_blocked'
    if name=='check':
        return 'check_pass'
    return 'ordinary_match' if logs['run']['stdout']==info['expect'] else 'ordinary_difference'

def read_trial(i,side):
    f=TRIALS/i/side
    raw=original_bytes(f/'result.json')
    t=json.loads(raw)
    info=shape(i,side)
    require(t['info']==info and raw==encoded(t) and
            t['pins']==PINS[i,side] and t['loaded'] is True,'stale receipt '+i)
    when=datetime.datetime.fromisoformat(t['at'])
    require(when.utcoffset()==datetime.timedelta(0), 'timestamp')
    logs=t['logs']
    used=[]
    for stage in checks(info['mode']):
        used.append(stage)
        item=logs[stage]
        require(type(item['timeout']) is bool and
                (item['code'] is None if item['timeout'] else type(item['code']) is int),'untyped result')
        for stream in ('stdout','stderr'):
            require(sha(original_bytes(f/(stage+'.'+stream)))==item[stream],'changed feedback '+i)
        if item['code']!=0:
            break
    require(set(logs)==set(used) and t['outcome']==observation(info,logs),'invalid observation '+i)
    return dict(**info,loaded=True,outcome=t['outcome'],observed=logs.get('run',{}).get('stdout',''),
                exit_code='timeout' if logs[used[-1]]['timeout'] else logs[used[-1]]['code'],
                at=t['at'],receipt=sha(raw))

def execute(i,side,path,h):
    info=shape(i,side)
    dest=TRIALS/i/side
    require(dest.resolve()==dest and STORE in dest.parents and not dest.is_symlink(),'receipt destination')
    if dest.exists():
        return read_trial(i,side)
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    t=TASKS[i]
    src=WORK/i/side
    pins,_=replay(t,side,path,h)
    pins={k:str(v)for k,v in pins.items()}
    require(pins==PINS[i,side],'selected graph differs '+i)
    spec=load(src/'result.json')
    body=manifest(t['crate'],spec['profile'])
    lock=original_bytes(src/'Cargo.lock')
    graph=load(src/'graph.json')
    client=EMPTY_CLIENT if info['mode']=='check' else normal.collect(i)['public']
    require(sha(client)==info['client'] and sha(lock)==pins['lock_sha256'] and
            fingerprint(graph)==pins['graph_sha256'] and body==original_bytes(src/'Cargo.toml'),
            'invalid build input '+i)
    with tempfile.TemporaryDirectory(dir=dest.parent) as stage, tempfile.TemporaryDirectory() as tmp:
        out=Path(stage).resolve()/'receipt'
        out.mkdir(mode=0o700)
        root=Path(tmp).resolve()
        require(fingerprint(extract(path,h,root/'subject'))==pins['source_tree'],'wrong source')
        lib=root/'client'
        (lib/'src').mkdir(parents=True)
        normal.copy_cache(root,lock,graph)
        inputs={'Cargo.lock':lock, 'Cargo.toml':body,'src/main.rs':client}
        for rel,b in inputs.items():
            (lib/rel).write_bytes(b)
        logs={}
        for name in checks(info['mode']):
            try:
                p=normal.isolated(root,[name,*FLAGS],environment(root),240)
                code,stdout,stderr=p.returncode,p.stdout,p.stderr
            except subprocess.TimeoutExpired as e:
                code,stdout,stderr=None,e.stdout or b'',e.stderr or b''
            require(all(original_bytes(lib/rel)==b for rel,b in inputs.items()),'inputs changed '+i)
            for stream,b in [('stdout',stdout),('stderr',stderr)]:
                (out/(name+'.'+stream)).write_bytes(b)
            logs[name]=dict(timeout=code is None,code=code,stdout=sha(stdout),stderr=sha(stderr))
            if code!=0:
                break
        trial=dict(info=info,loaded=True,pins=pins,logs=logs,outcome=observation(info,logs),
                   at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        (out/'result.json').write_bytes(encoded(trial))
        require(not dest.exists(),'concurrent collection')
        out.rename(dest)
    return read_trial(i,side)

def collect_pair(i):
    rows=[execute(i,s,path,h) for s,path,h in archives(TASKS[i])]
    require([r['side'] for r in rows]==list(SIDES),'pair order')
    print(i,' '.join(r['outcome']for r in rows),flush=True)
    return rows

def run(limit,jobs):
    os.umask(0o077)
    require(probe()==load(MAC/'environment.json') and normal.ALT is None,'wrong environment')
    require(TRIALS.resolve()==TRIALS and STORE_ROOT.is_dir(),'bad private destination')
    present=inventory()
    ids=ordered()[:limit]
    for i in ids:
        row,_=read_evidence(i)
        require(row['source_valid'] and {k:str(v)for k,v in row.items()}==present[i],'origin drift')
    with ThreadPoolExecutor(max_workers=jobs) as threads:
        rows=[row for pair in threads.map(collect_pair,ids) for row in pair]
    print(dict(pairs=len(rows)//2,results=dict(Counter(r['outcome'] for r in rows))))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--limit',type=int,required=True,choices=STEPS)
    a.add_argument('--jobs',type=int,default=3,choices=(1,2,3,4))
    opt=a.parse_args()
    run(opt.limit,opt.jobs)
