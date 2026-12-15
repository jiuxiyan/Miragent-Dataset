"""Run previously selected, hash-bound safe API controls only. Never accepts an archived program."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from catalog import (EX,HERE,PRIVATE,HOST,STORE,V4,archives,encoded,endpoints,fingerprint,
                     keyed,load,probe,queue,require,sha,table)
from projects import CACHE,WORK,extract,environment,manifest,check_graph,tomllib

CLIENTS=PRIVATE/'clients'
OUT=PRIVATE/'normal'
ROLES=['public','private']
ALT=None


def alternate(tool_dir,sysroot):
    global ALT
    ref=load(HERE/'compatibility.json')
    require(all(sha((tool_dir/k).read_bytes())==v for k,v in ref['binaries'].items()),
            'unexpected compatibility binaries')
    require((sysroot/'lib/rustlib'/HOST).is_dir() and tool_dir.is_absolute() and sysroot.is_absolute(),
            'wrong secondary sysroot')
    ALT=tool_dir,sysroot,fingerprint(ref)

SENSITIVE=[b'std::process',b'std::net',b'std::fs',b'include!',b'include_str!',b'include_bytes!',b'extern "C"',b'asm!']


def collect(i):
    base=CLIENTS/i
    require(base.resolve()==base and i in queue(),'not a controlled case')
    spec=load(base/'contract.json')
    pair={x:(base/(x+'.rs')).read_bytes() for x in ROLES}
    require(all((base/(x+'.rs')).resolve()==base/(x+'.rs') for x in ROLES),'indirect test')
    require(len(set(pair.values()))==2,'duplicate clients')
    for name,data in pair.items():
        require(data.startswith(b'#![forbid(unsafe_code)]') and sha(data)==spec['sources'][name]
                and not any(word in data for word in SENSITIVE),'unreviewed client '+i)
        require(b'assert' in data or b'println!' in data,'no observation')
    return pair


def copy_cache(root,lock,graph):
    """Allow builds to write only to an expendable copy of the selected registry inputs."""
    index,=(CACHE/'registry/index').glob('index.crates.io-*')
    active={tuple(row['package']) for row in graph if row['sources']=='registry'}
    cg=root/'cargo/registry'
    dest=cg/'index'/index.name
    dest.mkdir(parents=True)
    shutil.copyfile(index/'config.json',dest/'config.json')
    for record in tomllib.loads(lock.decode())['package']:
        if 'source' not in record:continue
        name=record['name']
        require(re.fullmatch('[a-zA-Z0-9_-]+',name),'bad crate name')
        prefix=str(len(name)) if len(name)<3 else '3/'+name[0] if len(name)==3 else name[:2]+'/'+name[2:4]
        rel=Path('.cache')/prefix.lower()/name.lower()
        if (index/rel).is_file():
            (dest/rel).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(index/rel,dest/rel)
        if (name,record['version']) not in active:continue
        package=name+'-'+record['version']+'.crate'
        f=CACHE/'registry/cache'/index.name/package
        require(sha(f.read_bytes())==record['checksum'],'changed package')
        out=cg/'cache'/index.name/package
        out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,out)


def isolated(root,cmd,env,deadline):
    home=Path.home()
    tools=home/'.rustup/toolchains/nightly-aarch64-apple-darwin/bin'
    flagroot=home/'Library/Caches/org.rust-lang.miri'
    if ALT:
        tools,flagroot,_=ALT
        env.update(MIRI=str(tools/'miri'),RUSTUP_TOOLCHAIN='nightly-2025-02-14')
    env.update(HOME=str(root/'home'),CARGO_HOME=str(root/'cargo'),MIRI_SYSROOT=str(flagroot),
               CARGO_BUILD_JOBS='2',PATH=str(tools)+':/usr/bin:/bin:/usr/sbin:/sbin',
               RUSTC=str(tools/'rustc'),RUSTDOC=str(tools/'rustdoc'))
    (root/'home').mkdir(exist_ok=True)
    restrictions='''(version 1)
(allow default)
(deny network*)
(deny file-write*)
(allow file-write* (subpath "{root}") (literal "/dev/null"))
(deny file-read-data (subpath "{home}"))
(allow file-read-data (subpath "{tools}") (subpath "{toolchain}") (subpath "{cache}"))
'''.format(root=root,home=home,tools=tools.parent,toolchain=(tools/"rustc").resolve().parents[1],cache=flagroot)
    if cmd[0]=='miri':
        env.pop('RUSTC',None)
        env['MIRI']=str(tools/'miri')
    return subprocess.run(['/usr/bin/sandbox-exec','-p',restrictions,str(tools/'cargo'),*cmd],
            cwd=root/'client',env=env,capture_output=True,timeout=deadline)


def run_arm(t,side,path,digest,folder,config,clients,release=False):
    i=t['a_id']
    out=folder/i/side
    require(out.resolve()==out and PRIVATE in out.parents,'private receipt location')
    if (out/'result.json').exists():
        prev=load(out/'result.json')
        require(prev['a_id']==i and prev['side']==side and prev['archive']==digest
                and prev['profile']==('release' if release else 'dev')
                and prev['profile_sha256']==(ALT[2] if ALT else load(HERE/'baseline.json')['environment'])
                and set(prev['attempts'])==set(clients)
                and all(prev['attempts'][r]['client']==sha(clients[r]) for r in clients),'stale run label')
        return prev
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    spec=load(config/'result.json')
    require(spec['result']=='verified' and spec['archive']==digest,'pending package')
    raw=load(config/'graph.json')
    require(fingerprint(raw)==spec['graph'],'graph drift')
    features=sorted({x.decode() for b in clients.values() for x in re.findall(rb'feature\s*=\s*"([a-zA-Z0-9_-]+)"',b)})
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        tree=extract(path,digest,root/'subject')
        require(fingerprint(tree)==spec['tree'],'source tree drift')
        lib=root/'client'
        (lib/'src/bin').mkdir(parents=True)
        body=manifest(t['crate'],spec['profile'])
        if features:body+=('[features]\n'+'\n'.join(x+'=[]' for x in features)+'\n').encode()
        lock=(config/'Cargo.lock').read_bytes()
        require(sha(lock)==spec['locked'],'changed lock')
        copy_cache(root,lock,raw)
        (lib/'Cargo.toml').write_bytes(body)
        (lib/'Cargo.lock').write_bytes(lock)
        (out/'client.toml').write_bytes(body)
        for role,code in clients.items():
            (lib/'src/bin'/(role+'.rs')).write_bytes(code)
            (out/(role+'.rs')).write_bytes(code)
        env=environment(root)
        # The app must stay inside a dedicated sibling workspace even when source archives contain Cargo settings.
        active=features if side=='reference' else []
        flags=['--offline','--locked']+(['--features',','.join(active)] if active else [])
        result=dict(a_id=i,side=side,archive=digest,profile='release' if release else 'dev',tree=spec['tree'],
                    graph=spec['graph'],lock=spec['locked'],adapter=active,host=HOST,
                    profile_sha256=ALT[2] if ALT else load(HERE/'baseline.json')['environment'],attempts={})
        def command(args,tag,limit=240):
            try:
                done=isolated(root,args+flags,env,limit)
            except subprocess.TimeoutExpired:
                return dict(status='timeout',code=None)
            (out/(tag+'.stderr')).write_bytes(done.stderr)
            (out/(tag+'.stdout')).write_bytes(done.stdout)
            return dict(status='ok' if not done.returncode else 'nonzero',code=done.returncode,
                        stdout_sha256=sha(done.stdout),stderr_sha256=sha(done.stderr))
        result['metadata']=command(['metadata','--format-version','1','--filter-platform',HOST],'metadata')
        if result['metadata']['code']==0:
            graph=json.loads((out/'metadata.stdout').read_bytes())
            nodes=keyed(graph['resolve']['nodes'],'id')
            subject=[p for p in graph['packages'] if Path(p['manifest_path'])==root/'subject/Cargo.toml']
            require(len(subject)==1 and subject[0]['name']==t['crate'] and sorted(
                    nodes[subject[0]['id']]['features'])==spec['active'],'feature drift')
            require(sorted((p['name'],p['version']) for p in graph['packages'])==
                    sorted(tuple(row['package']) for row in raw),'package set drift')
            for role,code in clients.items():
                head=['--quiet','--bin',role]+(['--release'] if release else [])
                record={'client':sha(code)}
                record['check']=command(['check',*head],role+'-check')
                if record['check']['code']==0:
                    record['miri']=command(['miri','run',*head],role+'-miri',300)
                result['attempts'][role]=record
            original={k:sha((root/'subject'/k).read_bytes()) for k in tree}
            require(original==tree,'source changed')
        require((lib/'Cargo.lock').read_bytes()==lock and (lib/'Cargo.toml').read_bytes()==body and
                all((lib/'src/bin'/(role+'.rs')).read_bytes()==src for role,src in clients.items()),'client drift')
        (out/'result.json').write_bytes(encoded(result))
        return result


def run_one(t,folder,release):
    i=t['a_id']
    try:
        clients=collect(i)
        for side,path,h in archives(t):
            config=WORK/i/side
            row=run_arm(t,side,path,h,folder,config,clients,release)
            print(i,side,row['metadata']['code'],[(r.get('check',{}).get('code'),r.get('miri',{}).get('code')) for r in row['attempts'].values()],flush=True)
        return True
    except Exception as e:
        print(i,type(e).__name__,str(e)[:85],flush=True)
        return False


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',required=True)
    ap.add_argument('--ids',nargs='+',choices=sorted(queue()))
    ap.add_argument('--batches',nargs='+')
    ap.add_argument('--release',action='store_true')
    ap.add_argument('--compat',type=Path,nargs=2,metavar=('BIN','SYSROOT'))
    ap.add_argument('--jobs',type=int,default=2,choices=range(1,5))
    args=ap.parse_args()
    require(re.fullmatch('[A-Za-z0-9_-]+',args.run) and (args.ids or args.batches),'choose a run and scope')
    require(probe()==load(HERE/'environment.json'),'pinned toolchain required')
    if args.compat:alternate(*args.compat)
    tasks=endpoints()
    names=[i for i,r in queue().items() if i in (args.ids or []) or r['batch'] in (args.batches or [])]
    with ThreadPoolExecutor(args.jobs) as pool:
        results=list(pool.map(lambda i:run_one(tasks[i],OUT/args.run,args.release),names))
    require(bool(results) and all(results),'incomplete client collection')
