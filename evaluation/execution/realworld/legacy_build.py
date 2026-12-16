"""Only type-check an empty consumer of the two dated library releases. No historical application."""
from source_records import *
import datetime, re, tempfile, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
from projects import extract, environment, tomllib, CACHE, REGISTRY
from field_probe import EMPTY_CLIENT,normal,read_trial
from locked import dep,registry_index
from followup import FOLLOW,runstep,resolve,first
import reader

DAYS='2021-03-01'
CASES=('A-093','A-105')
PROFILE='historical_toolchain'
BASE=STORE_ROOT/'compat'
BIN=BASE/'rustup/toolchains'/('nightly-'+DAYS+'-'+HOST)/'bin'
BIN_HASH={'cargo':'5bbfd87966cbdbeccd164acbc1954ff1aae5276ae64308b444b116d8a71e9af6',
          'rustc':'77ba0cd62a9beea5af5b3f95b90d8dc4d3e519bdf880a821c5bddf9c2aea5da3',
          'rustdoc':'417a05a4abb28b85204a061325f08103715170f243f0a38fdb11890ab8c01e12'}
TOOL=fingerprint([HOST,DAYS,BIN_HASH])
def configure():
    require(BIN.resolve()==BIN and {k:sha(original_bytes(BIN/k))for k in BIN_HASH}==BIN_HASH,
            'missing or mismatched archived compiler')
    normal.ALT=(BIN,BIN.parent,TOOL)

def obtain(host,path):
    require(host in ('index.crates.io','static.crates.io') and re.fullmatch('[a-zA-Z0-9./_+-]+',path) and
            '..'not in path and not path.startswith('/'),'invalid dependency name')
    return subprocess.check_output(['/usr/bin/curl','-q','-fsS','--max-time','40','--retry','2',
        '--proto','=https','--max-filesize','32000000','https://'+host+'/'+path],timeout=160)

def dated(name,root,download):
    key=dep.index_key(name)
    line=BASE/'dated-index'/key
    if not line.exists():
        files=[z/'.cache'/key for z in (registry_index(),CACHE/'registry/index'/registry_index().name)]
        found=next((x for x in files if x.is_file()),None)
        if found:
            items=[json.loads(b)for b in original_bytes(found).split(b'\0')if b.startswith(b'{')]
        else:
            require(download,'index not cached '+name)
            items=list(map(json.loads,obtain('index.crates.io',key).splitlines()))
        take=[v for v in items if v['name']==name and 'pubtime'in v and v['pubtime'][:10]<=DAYS]
        require(take and all(reader.is_digest(j['cksum'])for j in take),'unavailable historical dependency '+name)
        compare({line:reader.jsonl(take)},True)
    data=original_bytes(line)
    validated=list(map(json.loads,data.splitlines()))
    require(validated and all(v['name']==name and v['pubtime'][:10]<=DAYS for v in validated),'dated index')
    out=root/'index'/key
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(data)

def store_package(p,reg,download):
    h=p['checksum']
    name,ver=p['name'],p['version']
    require(p['source']==REGISTRY and reader.is_digest(h) and
            re.fullmatch('[A-Za-z0-9_+-]+',name) and re.fullmatch('[a-zA-Z0-9._+-]+',ver),'bad registry selector')
    f=reg/'index'/dep.index_key(name)
    records=[json.loads(b)for b in original_bytes(f).splitlines()]
    require(any(v['name']==name and v['vers']==ver and v['cksum']==h and v['pubtime'][:10]<=DAYS
               for v in records),'selection outside dated catalog')
    filename=f'{name}-{ver}.crate'
    container=BASE/'dated-deps'/filename
    local=next((x for x in [container, CACHE/'registry/cache'/registry_index().name/filename,
        Path.home()/'.cargo/registry/cache'/registry_index().name/filename]if x.is_file()),None)
    if local:
        raw=original_bytes(local)
    else:
        require(download,'uncached dependency '+filename)
        raw=obtain('static.crates.io','crates/'+name+'/'+filename)
    require(sha(raw)==h,'mismatched dependency')
    if not container.exists():
        compare({container:raw},True)
    (reg/filename).write_bytes(raw)
    return h

def prepare(i,s,path,h,download,box=False):
    """Create only a dated dependency lock, with a private source cache. Nothing is built here."""
    require(i in CASES,'restricted scope')
    require(not box or i=='A-093','optional profile only for containers')
    output=BASE/('dated-box' if box else 'dated-locks')/i/s
    if (output/'Cargo.lock').is_file():
        return
    with tempfile.TemporaryDirectory()as td:
        root=Path(td).resolve()
        reg=root/'registry'
        lib=root/'client'
        (lib/'src').mkdir(parents=True)
        (root/'cargo').mkdir()
        graph=load(WORK/i/s/'graph.json')
        spec=load(WORK/i/s/'result.json')
        body=normal.manifest(TASKS[i]['crate'],spec['profile']).replace(b'edition="2021"',b'edition="2018"')
        if box:
            require(b'features=[]'in body,'unexpected feature list')
            body=body.replace(b'features=[]',b'features=["box","default_allocator"]')
        require(fingerprint(extract(path,h,root/'subject'))==PINS[i,s]['source_tree'],'source integrity')
        (lib/'Cargo.toml').write_bytes(body)
        (lib/'src/main.rs').write_bytes(EMPTY_CLIENT)
        (root/'cargo/config').write_bytes(local_config(reg))
        (reg/'index').mkdir(parents=True)
        added=set()
        for turn in range(125):
            p=normal.isolated(root,['generate-lockfile','--offline'],environment(root),90)
            if p.returncode==0:
                break
            hit=re.search(r"no matching package named [\x60']([A-Za-z0-9_-]+)[\x60']",p.stderr.decode(errors='replace'))
            if not hit or hit[1] in added:
                (BASE/(i+'-'+s+'.resolve.err')).write_bytes(p.stderr)
                raise ValueError('inspect resolution '+i+' '+s)
            added.add(hit[1])
            dated(hit[1],reg,download)
        require(p.returncode==0,'too many dependencies')
        lock=original_bytes(lib/'Cargo.lock')
        packages=[v for v in tomllib.loads(lock.decode())['package'] if 'source' in v]
        with ThreadPoolExecutor(max_workers=4)as pool:
            pins=list(pool.map(lambda r:store_package(r,reg,download),packages))
        compare({output/'Cargo.toml':body,output/'Cargo.lock':lock,output/'selection.json':
                encoded(dict(a_id=i,side=s,archive=h,cut=DAYS,compiler=TOOL,dependencies=len(pins),
                             pins=fingerprint(sorted(pins)),lock=sha(lock),client=sha(EMPTY_CLIENT)))},True)
        print(i,s,'historical dependency set',len(pins),flush=True)

def local_config(reg):
    return ('[source.crates-io]\nreplace-with="dated"\n[source.dated]\nlocal-registry='+
            json.dumps(str(reg))+'\n').encode()

LLD_HOME=Path.home()/'.rustup/toolchains'/('nightly-'+HOST)
LINKERS={'gcc-ld/ld64.lld':'be5deded8cb8319aec83b635a71c7b28f1bc3696a2bcad7101007948fcfe7d3f',
         'rust-lld':'fd6959f2a3149d7aafea19014e4164a03429a9c4e0593e8b1a38f1efa0e73a1f'}
COMBINED=fingerprint([TOOL,ENV,LINKERS])
LLD_RESULTS=STORE_ROOT/'linked'

def run(i,s,path,h,lld=False):
    flags=None
    if lld:
        ld=LLD_HOME/'lib/rustlib'/HOST/'bin'
        require(all(sha(original_bytes(ld/k))==v for k,v in LINKERS.items()),'linker changed')
        normal.ALT=(BIN,LLD_HOME,COMBINED)
        flags='-C link-arg=-fuse-ld='+str(ld/'gcc-ld/ld64.lld')
    spec=BASE/'dated-locks'/i/s
    binding=load(spec/'selection.json')
    dest=(LLD_RESULTS if lld else FOLLOW)/i/s
    require(i in CASES and dest.resolve()==dest and STORE in dest.parents,'bad receipt path')
    if dest.exists():
        return verify_one(i,s,lld)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory()as td,tempfile.TemporaryDirectory(dir=dest.parent)as scratch:
        root=Path(td).resolve()
        out=Path(scratch)/'receipt'
        out.mkdir()
        lib=root/'client'
        (lib/'src').mkdir(parents=True)
        (root/'cargo').mkdir()
        reg=root/'registry'
        tree=extract(path,h,root/'subject')
        require(fingerprint(tree)==PINS[i,s]['source_tree'],'incorrect release tree')
        body=original_bytes(spec/'Cargo.toml')
        lock=original_bytes(spec/'Cargo.lock')
        packages=[v for v in tomllib.loads(lock.decode())['package'] if 'source'in v]
        for name in sorted({v['name'] for v in packages}):
            dated(name,reg,False)
        pins=[store_package(p,reg,False)for p in packages]
        require(binding['compiler']==TOOL and binding['archive']==h and binding['lock']==sha(lock) and
                binding['pins']==fingerprint(sorted(pins)),'different vintage build')
        (root/'cargo/config').write_bytes(local_config(reg))
        inputs={'Cargo.lock':lock,'Cargo.toml':body,'src/main.rs':EMPTY_CLIENT}
        for k,b in inputs.items():
            (lib/k).write_bytes(b)
        logs={}
        ret,raw=runstep(root,out,'metadata',['metadata','--format-version','1','--filter-platform',HOST],logs)
        graph=''
        outcome='metadata_blocked'
        if not ret:
            graph=resolve(root,i,s,raw)
            ret,_=runstep(root,out,'check',['check','--quiet'],logs,flags)
            outcome='check_blocked' if ret else 'check_pass'
        require(all(original_bytes(lib/k)==b for k,b in inputs.items()) and
                all(sha(original_bytes(root/'subject'/k))==v for k,v in tree.items()),'source or lock changed')
        data=dict(a_id=i,side=s,parent=first(i,s),archive=h,profile=PROFILE,client=sha(EMPTY_CLIENT),
            expected='',environment=TOOL,manifest=sha(body),lock=sha(lock),resolved=graph,observed='',
            outcome=outcome,at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
        if lld:
            first_attempt=verify_one(i,s)
            require(first_attempt['outcome']=='check_blocked','unnecessary retry')
            data.update(profile='historical_llvm',environment=COMBINED,supersedes=first_attempt['receipt'])
        (out/'result.json').write_bytes(encoded(dict(data=data,logs=logs)))
        require(not dest.exists(),'concurrent collection')
        out.rename(dest)
    return verify_one(i,s,lld)

def verify_one(i,s,lld=False):
    dest=(LLD_RESULTS if lld else FOLLOW)/i/s
    spec=BASE/'dated-locks'/i/s
    raw=original_bytes(dest/'result.json')
    result=json.loads(raw)
    info,logs=result['data'],result['logs']
    if lld:
        previous=verify_one(i,s)
        require(info['supersedes']==previous['receipt']and
                all(info[k]==previous[k]for k in ('archive','client','manifest','lock','parent','resolved')),
                'source changed during linker retry')
    require(raw==encoded(result)and info['parent']==first(i,s) and info['archive']==PINS[i,s]['archive_sha256']
        and info['a_id']==i and info['side']==s and info['profile']==('historical_llvm'if lld else PROFILE) and info['environment']==(COMBINED if lld else TOOL)
        and info['client']==sha(EMPTY_CLIENT) and info['manifest']==sha(original_bytes(spec/'Cargo.toml'))
        and info['lock']==sha(original_bytes(spec/'Cargo.lock'))and not info['expected']and not info['observed'],
        'wrong dated outcome')
    require(set(logs)==({'metadata'}if logs['metadata']['code']!=0 else {'metadata','check'}) and
        info['outcome']==('metadata_blocked' if logs['metadata']['code']!=0 else
        'check_pass' if logs['check']['code']==0 else 'check_blocked'),'result did not match')
    for key in logs:
        for stream in ('stdout','stderr'):
            require(sha(original_bytes(dest/(key+'.'+stream)))==logs[key][stream],'changed dated evidence')
    return dict(**info,receipt=sha(raw))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prefetch',action='store_true')
    p.add_argument('--id',choices=CASES)
    p.add_argument('--lld',action='store_true')
    p.add_argument('--box',action='store_true',help='cache the extra normal client dependencies for A-093 only')
    a=p.parse_args()
    os.umask(0o077)
    configure()
    for i in ([a.id] if a.id else CASES):
        for s,path,h in archives(TASKS[i]):
            prepare(i,s,path,h,a.prefetch,a.box)
            if not (a.prefetch or a.box):
                print(i,s,run(i,s,path,h,a.lld)['outcome'],flush=True)
