"""Revisit real build failures or check-only cases using fixed, positive, screened clients."""
import datetime, tempfile, functools, re, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from source_records import *
from field_probe import TRIALS,EMPTY_CLIENT,OBS,FLAGS,normal,environment,extract,probe,read_trial
from projects import CACHE,REGISTRY,tomllib
import reader

FOLLOW=STORE_ROOT/'followup'
ALT_ENV=load(MAC/'compatibility.json')
ORIGINAL={'A-078':34,'A-091':32,'A-094':32,'A-066':32}
COMPAT=('A-024','A-026')
REGISTRY_CASES=('A-072','A-097','A-107')
SUPPORT={'A-022':30,'A-104':34,'A-072':30}
LIMITED=('A-003','A-051','A-053','A-054','A-080','A-081')
SPECIAL=('A-069',)
RETRY={**{i:'original_lock' for i in ORIGINAL},**{i:'earlier_compiler' for i in COMPAT},
       **{i:'registry_release' for i in REGISTRY_CASES},'A-069':'adjusted_lock',
       **{i:'narrow_control' for i in LIMITED},'A-022':'prior_native','A-104':'prior_native',
       'A-082':'public_control'}
CHECK_ONLY={'A-097','A-107'}
LATE={'A-093','A-105'}
SELECT=('A-091','A-094','A-066')
TARGETED=STORE_ROOT/'targeted'
GROUPS={'base':tuple(k for k in RETRY if k not in COMPAT),'compat':COMPAT,'targeted':SELECT}

def past(i):
    if i in CHECK_ONLY:
        return []
    if i in ORIGINAL:
        rows=load(MAC/f'batches/P5.{ORIGINAL[i]}/original.csv')
    elif i in COMPAT:
        rows=[r for f in sorted(MAC.glob('batches/P5.*/compatibility.csv')) for r in load(f)]
    elif i in SPECIAL:
        rows=[dict(r,run=r['round'],miri=r['outcome'],stdout_sha256=r['output_sha256'])
              for r in load(EX/'continuation/P5.46/observations.csv')if r['series']=='revised']
    elif i in SUPPORT:
        rows=load(MAC/f'batches/P5.{SUPPORT[i]}/supplementary.csv')
        return [r for r in rows if r['a_id']==i and r['role']=='public']
    else:
        rows=OBS[i]
    return [r for r in rows if r['role']=='public' and r['a_id']==i]

def positive(i):
    require(i in RETRY and (i not in BEHAVIOR or i in CHECK_ONLY),'disputed behavior excluded')
    if i in CHECK_ONLY:
        return EMPTY_CLIENT,''
    prior=past(i)
    if i in SPECIAL:
        import benign
        code=benign.approved(i,'revised')['public']
    else:
        code=normal.collect(i)['public']
    require(len(prior)==4 and len({r['run'] for r in prior})==2 and
            len({(r['side'],r['run'])for r in prior if r['side'] in SIDES})==4 and
            all(r['compile']=='pass'for r in prior) and b'feature =' not in code,'non-uniform control '+i)
    if i in SUPPORT:
        results=set()
        for r in prior:
            f=PRIVATE/'secondary'/r['run']/i/r['side']/'receipt.json'
            p=load(f)
            v=p['results']['public']
            require(r['observation']=='pass' and v['compile']==v['run']==0 and
                    p['archive']==PINS[i,r['side']]['archive_sha256'] and v['client']==sha(code)
                    and sha(original_bytes(f.parent/'public-run.stdout'))==v['stdout'],'wrong native comparison')
            results.add(v['stdout'])
    else:
        require(all(r['client_sha256']==sha(code) and r['miri']=='pass' for r in prior),'unverified client '+i)
        results={r['stdout_sha256']for r in prior}
    expected,=results
    require(reader.is_digest(expected),'expected output missing')
    return code,expected

def use_compat(tools):
    require(tools.is_absolute(),'provide archived tools')
    normal.alternate(tools,tools.parent)
    require(normal.ALT[2]==fingerprint(ALT_ENV),'tool mismatch')

def first(i,side):
    require(read_trial(i,side)['mode']=='check','only check-only cases revisited')
    return sha(original_bytes(TRIALS/i/side/'result.json'))

def historical_profiles():
    import original_checks as direct,compile_views as cv
    jobs={}
    # The direct client loader extends the shared registry with a distinct supply pool.
    # Freeze the compilation catalog before those additions to keep both origins auditable.
    high,proofs,metadata,extra,data=cv.prepare(False)
    cv.validate(proofs,metadata)
    original,extras,material=direct.prepare(('A-091','A-094','A-066'))
    for i in ORIGINAL:
        for side in SIDES:
            prev=[r for r in past(i) if r['side']==side]
            key,={r['view']for r in prev}
            candidates,e,m=(high,extra,data) if i=='A-078' else (original,extras,material)
            item,=[q for q in candidates if q['i']==i and q['side']==side and q['view']==key]
            require(all(r['archive']==PINS[i,side]['archive_sha256'] and sha(item['body'])==r['relocated'] and
                    sha(item['lock'])==r['lock'] for r in prev),'cannot bind original lock')
            jobs[i,side]=(item,e,m)
    return jobs

def registry(root,i,s,path,h,cfg,lock,graph):
    import secondary
    if i!='A-107':
        return secondary.locked_registry(root,TASKS[i],path,h,cfg,lock,graph)
    name=TASKS[i]['crate']
    ver=TASKS[i]['version' if s=='old' else 'reference_endpoint']
    raw=original_bytes(STORE_ROOT/'compat/index'/name)
    row,=[q for q in map(json.loads,raw.splitlines())if q['name']==name and q['vers']==ver and q['cksum']==h]
    pref=f'name = "{name}"\nversion = "{ver}"\n'
    require(lock.count(pref.encode())==1 and name=='scratchpad','ambiguous registry record')
    extended=pref+f'source = "{REGISTRY}"\nchecksum = "{h}"\n'
    index,=(root/'cargo/registry/index').glob('index.crates.io-*')
    f=index/'.cache'/name[:2]/name[2:4]/name
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_bytes(b'\x03\x02\x00\x00\x00etag: "offline"\x00'+ver.encode()+b'\0'+reader.packed(row)+b'\0')
    dest=root/'cargo/registry/cache'/index.name/f'{name}-{ver}.crate'
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(original_bytes(path))
    require(sha(dest.read_bytes())==h,'wrong registry archive')
    return normal.manifest(name,cfg['profile']).replace(b'path="../subject"',f'version="={ver}"'.encode()),\
           lock.replace(pref.encode(),extended.encode())

def configure(root,i,s,path,h,profiles):
    if i in ORIGINAL:
        import locked
        item,extra,data=profiles[i,s]
        locked.overlay(item,root/'cargo',extra,data)
        require(item['subject']==original_bytes(root/'subject/Cargo.toml'),'altered package declaration')
        return item['body'],item['lock']
    folder=(PRIVATE/'adjusted' if i=='A-069' else WORK)/i/s
    cfg=load(folder/'result.json')
    graph=load(folder/'graph.json')
    body=original_bytes(folder/'Cargo.toml')
    lock=original_bytes(folder/'Cargo.lock')
    require(cfg['archive']==h and cfg['result']=='verified' and cfg['locked']==sha(lock) and
            cfg['graph']==fingerprint(graph) and body==normal.manifest(TASKS[i]['crate'],cfg['profile']),
            'wrong dependency selection')
    normal.copy_cache(root,lock,graph)
    if i in REGISTRY_CASES:
        return registry(root,i,s,path,h,cfg,lock,graph)
    return body,lock

def resolve(root,i,s,raw):
    t=TASKS[i]
    data=json.loads(raw)
    by=keyed(data['packages'],'id')
    nodes=keyed(data['resolve']['nodes'],'id')
    top=data['resolve']['root']
    require(Path(by[top]['manifest_path'])==root/'client/Cargo.toml'and top in nodes,'wrong workspace')
    p,=[by[k]for k in nodes[top]['dependencies'] if by[k]['name']==t['crate']]
    require(p['version']==t['version' if s=='old' else 'reference_endpoint'],'wrong dependency version')
    package_root=Path(p['manifest_path']).parent
    if i in REGISTRY_CASES:
        require(p['source']==REGISTRY and root/'cargo/registry/src' in package_root.parents,
                'expected exact indexed release')
        files=[f for f in (root/'subject').rglob('*')if f.is_file()]
        require(files and all(original_bytes(package_root/f.relative_to(root/'subject'))==original_bytes(f)
                              for f in files),'registry source mismatch')
    else:
        require(package_root==root/'subject'and not p['source'],'wrong dependency path')
    require(set(by)==set(nodes),'unresolved crate')
    return fingerprint(sorted((pkg['name'],pkg['version'],pkg.get('source')or'path',
                             sorted(nodes[k]['features']))for k,pkg in by.items()))

def runstep(root,out,key,cmd,logs,flags=None):
    try:
        env=environment(root)
        if flags is not None:
            env['RUSTFLAGS']=flags
        p=normal.isolated(root,[*cmd,'--offline','--locked'],env,360)
        code,raw,err=p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e:
        code,raw,err=None,e.stdout or b'',e.stderr or b''
    for suffix,b in [('stdout',raw),('stderr',err)]:
        (out/(key+'.'+suffix)).write_bytes(b)
    logs[key]=dict(code=code,stdout=sha(raw),stderr=sha(err))
    return code,raw

def result(logs,expected):
    for name in ('metadata','check','run'):
        if name in logs and logs[name]['code']!=0:
            return name+'_blocked'
    if not expected:
        return 'check_pass'
    return 'ordinary_match' if logs['run']['stdout']==expected else 'ordinary_difference'

def execute(i,s,path,h,profiles,directed=False):
    code,expected=positive(i)
    prior=first(i,s)
    dest=(TARGETED if directed else FOLLOW)/i/s
    only=[]
    if directed:
        require(i in SELECT and verify_one(i,s)['outcome']=='check_blocked','no previous target selection fault')
        only=['--bin','control_public']
    require(dest.resolve()==dest and STORE in dest.parents and
           (normal.ALT is not None)==(i in COMPAT),'environment isolation')
    if dest.exists():
        return verify_one(i,s,directed)
    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as td,tempfile.TemporaryDirectory(dir=dest.parent)as scratch:
        root=Path(td).resolve()
        out=Path(scratch)/'receipt'
        out.mkdir(mode=0o700)
        lib=root/'client'
        (lib/'src').mkdir(parents=True)
        tree=extract(path,h,root/'subject')
        require(fingerprint(tree)==PINS[i,s]['source_tree'],'release changed')
        body,lock=configure(root,i,s,path,h,profiles)
        entry='src/bin/control_public.rs' if directed else 'src/main.rs'
        (lib/entry).parent.mkdir(parents=True,exist_ok=True)
        inputs={'Cargo.toml':body,'Cargo.lock':lock,entry:code}
        for k,b in inputs.items():
            (lib/k).write_bytes(b)
        for name in ('Cargo.toml','Cargo.lock'):
            (out/name).write_bytes(inputs[name])
        logs={}
        ret,raw=runstep(root,out,'metadata',['metadata','--format-version','1','--filter-platform',HOST],logs)
        graph=''
        if ret==0:
            graph=resolve(root,i,s,raw)
            if directed:
                metadata=json.loads(raw)
                top,=[p for p in metadata['packages'] if p['id']==metadata['resolve']['root']]
                chosen=[Path(t['src_path']) for t in top['targets'] if t['name']=='control_public']
                require(chosen==[lib/entry],'unexpected normal target')
            ret,_=runstep(root,out,'check',['check','--quiet',*only],logs)
            if not ret and expected:
                runstep(root,out,'run',['run','--quiet',*only],logs)
        require(all(original_bytes(lib/k)==b for k,b in inputs.items()) and
                all(sha(original_bytes(root/'subject'/k))==v for k,v in tree.items()),'changed build input')
        data=dict(a_id=i,side=s,parent=prior,archive=h,profile=RETRY[i],client=sha(code),expected=expected,
            environment=normal.ALT[2] if normal.ALT else ENV,
            manifest=sha(body),lock=sha(lock),resolved=graph,observed=logs.get('run',{}).get('stdout',''),
            outcome=result(logs,expected),at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        if directed:
            data['supersedes']=sha(original_bytes(FOLLOW/i/s/'result.json'))
        (out/'result.json').write_bytes(encoded(dict(data=data,logs=logs)))
        require(not dest.exists(),'concurrent collection')
        out.rename(dest)
    return verify_one(i,s,directed)

def verify_one(i,s,directed=False):
    dest=(TARGETED if directed else FOLLOW)/i/s
    raw=original_bytes(dest/'result.json')
    meta=json.loads(raw)
    logs,v=meta['logs'],meta['data']
    src,expected=positive(i)
    if directed:
        initial=verify_one(i,s)
        require(initial['outcome']=='check_blocked' and v['supersedes']==initial['receipt'] and
                all(v[k]==initial[k] for k in ('client','archive','environment','lock','manifest')),'replaced configuration')
    require(raw==encoded(meta) and v['a_id']==i and v['side']==s and v['profile']==RETRY[i] and
            v['parent']==first(i,s) and v['client']==sha(src) and v['expected']==expected and
            v['environment']==(fingerprint(ALT_ENV) if i in COMPAT else ENV) and
            v['archive']==PINS[i,s]['archive_sha256'] and v['lock']==sha(original_bytes(dest/'Cargo.lock')) and
            v['manifest']==sha(original_bytes(dest/'Cargo.toml')) and v['outcome']==result(logs,expected)
            and v['observed']==logs.get('run',{}).get('stdout',''),'wrong follow-up binding')
    stages={'metadata'}
    if logs['metadata']['code']==0:
        stages.add('check')
        require(reader.is_digest(v['resolved']),'graph')
        if logs['check']['code']==0 and expected:
            stages.add('run')
    require(set(logs)==stages,'stage coverage')
    for step in logs:
        for stream in ('stdout','stderr'):
            require(sha(original_bytes(dest/(step+'.'+stream)))==logs[step][stream],'stale follow-up evidence')
    return dict(**v,receipt=sha(raw))

def launch(group,tools):
    os.umask(0o077)
    require(probe()==load(MAC/'environment.json'),'wrong platform')
    if group=='compat':
        use_compat(tools)
    profiles=historical_profiles() if group in ('base','targeted')else {}
    def pair(i):
        rows=[execute(i,s,p,h,profiles,group=='targeted')for s,p,h in archives(TASKS[i])]
        print(i,RETRY[i],*(v['outcome'] for v in rows),flush=True)
    with ThreadPoolExecutor(max_workers=3)as pool:
        list(pool.map(pair,GROUPS[group]))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--batch',choices=GROUPS,required=True)
    ap.add_argument('--compat-bin',type=Path)
    args=ap.parse_args()
    require(bool(args.compat_bin)==(args.batch=='compat'),'use archived toolchain for compat only')
    launch(args.batch,args.compat_bin)
