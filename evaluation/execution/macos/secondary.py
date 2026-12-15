"""Supplementary checks, isolated from the primary macOS evidence and admission."""
import argparse
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import tempfile
import json
import shutil
import re

from catalog import (EX, HERE, HOST, PRIVATE, archives, encoded, endpoints, fingerprint, keyed,
                     load, probe, require, sha, table)
from projects import (CACHE, REGISTRY, WORK, environment, extract, manifest, tomllib)
from normal import collect, copy_cache, isolated

# These two test-only clients parse short, valid JSON arrays. This is not a target runner.
JSON_CLIENTS={'public':'becb3f378cdbf165c11b69555ebf29a19186ffeded47d9cbc56c7fdf50dfb5b5',
              'private':'8ff44f5e9f1cfc9739e08cc46a95f831485cd6b4763004e83cf7474c17d3db15'}
# Only a normal round trip of locally generated typed data. No external byte input.
NATIVE={'A-022':JSON_CLIENTS,'A-104':{
    'private':'e9b9502faf5bd6a468ccefdb36dbc319b272dccc588ece73ace9d1d39da8e6b7',
    'public':'2f0b46d082068d5ef843bf77b215016feac7f6871afb39e096afec2bec1a8df9'}}
OUT=PRIVATE/'secondary'


def locked_registry(root,t,path,h,spec,lock,graph):
    name=t['crate']
    version=path.stem[len(name)+1:]
    prefix='name = "'+name+'"\nversion = "'+version+'"\n'
    source='source = "'+REGISTRY+'"\nchecksum = "'+h+'"\n'
    require(lock.count(prefix.encode())==1,'ambiguous subject')
    updated=lock.replace(prefix.encode(),(prefix+source).encode())
    label=path.name
    cache,=(CACHE/'registry/cache').glob('index.crates.io-*')
    index=CACHE/'registry/index'/cache.name
    local=root/'cargo/registry/index'/cache.name
    suffix=(str(len(name)) if len(name)<3 else '3/'+name[0] if len(name)==3 else name[:2]+'/'+name[2:4])
    key=Path('.cache')/suffix.lower()/name.lower()
    lines=(index/key).read_bytes().split(b'\0')
    hits=[json.loads(s) for s in lines if s.startswith(b'{') and h.encode() in s]
    require(len(hits)==1 and hits[0]['name']==name and hits[0]['vers']==version and hits[0]['cksum']==h,
            'not the indexed release')
    (local/key).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(index/key,local/key)
    dest=root/'cargo/registry/cache'/cache.name/label
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,dest)
    require(sha(dest.read_bytes())==h,'registry archive')
    body=manifest(name,spec['profile']).replace(b'path="../subject"',('version="='+version+'"').encode())
    return body,updated


def run(t,side,path,h,id_run):
    i=t['a_id']
    native=i in NATIVE
    d=OUT/id_run/i/side
    if (d/'receipt.json').exists():return load(d/'receipt.json')
    d.mkdir(mode=0o700,parents=True,exist_ok=True)
    conf=WORK/i/side
    spec=load(conf/'result.json')
    graph=load(conf/'graph.json')
    codes=collect(i)
    require(spec['archive']==h and fingerprint(graph)==spec['graph'],'wrong release')
    if native:require({r:sha(b) for r,b in codes.items()}==NATIVE[i],'unaudited native source')
    with tempfile.TemporaryDirectory() as td:
        root=Path(td).resolve()
        lib=root/'client'
        (lib/'src/bin').mkdir(parents=True)
        env=environment(root)
        locked=(conf/'Cargo.lock').read_bytes()
        require(sha(locked)==spec['locked'],'source lock mismatch')
        copy_cache(root,locked,graph)
        if native:
            require(fingerprint(extract(path,h,root/'subject'))==spec['tree'],'source drift')
            body,lock=manifest(t['crate'],spec['profile']),locked
        else:
            body,lock=locked_registry(root,t,path,h,spec,locked,graph)
        for role,b in codes.items():(lib/'src/bin'/(role+'.rs')).write_bytes(b)
        for name,b in [('Cargo.lock',lock),('Cargo.toml',body)]:
            (lib/name).write_bytes(b)
            (d/name).write_bytes(b)
        rec=dict(a_id=i,side=side,run=id_run,archive=h,profile_sha256=load(HERE/'baseline.json')['environment'],
                 mode='native_legal_only' if native else 'registry_legal_miri',lock=sha(lock),results={})
        def step(tag,cmd):
            z=isolated(root,cmd+['--offline','--locked'],env,300)
            (d/(tag+'.stdout')).write_bytes(z.stdout)
            (d/(tag+'.stderr')).write_bytes(z.stderr)
            return z
        meta=step('meta',['metadata','--format-version','1','--filter-platform',HOST])
        require(meta.returncode==0,'metadata '+i+' '+side)
        data=json.loads(meta.stdout)
        require(sorted((x['name'],x['version']) for x in data['packages'])==
                sorted(tuple(x['package']) for x in graph),'dependency changed')
        if not native:
            dep,=[p for p in data['packages'] if p['name']==t['crate']]
            require(dep['source']==REGISTRY and root in Path(dep['manifest_path']).parents,'not a registry dependency')
        for role,b in codes.items():
            args=['--quiet','--bin',role]
            c=step(role+'-check',['check',*args])
            v=dict(client=sha(b),compile=c.returncode,run=None)
            if c.returncode==0:
                z=step(role+'-run',(['run'] if native else ['miri','run'])+args)
                v.update(run=z.returncode,stdout=sha(z.stdout),stderr=sha(z.stderr))
            rec['results'][role]=v
        require((lib/'Cargo.lock').read_bytes()==lock and (lib/'Cargo.toml').read_bytes()==body,'drift')
        (d/'receipt.json').write_bytes(encoded(rec))
        return rec


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ids',nargs='+',choices=['A-072','A-097','A-022','A-104'],required=True)
    p.add_argument('--series',required=True)
    args=p.parse_args()
    require(probe()==load(HERE/'environment.json') and re.fullmatch('[a-z0-9_-]+',args.series),'wrong suite')
    tasks=endpoints()
    def one(i):
        for runid in [args.series+'a',args.series+'b']:
            for side,path,h in archives(tasks[i]):
                rec=run(tasks[i],side,path,h,runid)
                print(i,side,runid,[(r['compile'],r['run']) for r in rec['results'].values()],flush=True)
    with ThreadPoolExecutor(3) as pool:list(pool.map(one,args.ids))
