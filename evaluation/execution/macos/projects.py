"""Create non-scoring macOS dependency views of the actual published crates. Metadata only."""
import argparse
from collections import Counter
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import tempfile
try:
    import tomllib
except ImportError:
    import tomli as tomllib

from catalog import (EX,HERE,HOST,PRIVATE,STORE,V4,archives,encoded,endpoints,
                     fingerprint,keyed,load,probe,queue,require,sha,table)

CACHE=PRIVATE/'cache'
WORK=PRIVATE/'projects'
REGISTRY='registry+https://github.com/rust-lang/crates.io-index'
# These are legal-client profiles. Distinguish them from the as-yet-unapproved task scope.
PROFILES={
    'A-119': (False,[]), 'A-075':(False,['std']), 'A-062':(True,[]), 'A-074':(False,[]),
    'A-042':(False,['safe-decode','safe-encode','std']),'A-063':(False,[]),
    'A-008':(True,[]),'A-034':(True,[]),'A-093':(False,[]),'A-113':(True,[]),
    'A-117':(False,[]),'A-073':(False,[]),
}


def choices(t):
    i=t['a_id']
    j=load(STORE/'cases'/i/'index.json')
    profiles=set()
    for view in j['projects']:
        if view['binding'] not in ('old','reference') or view['layout']!='direct':
            continue
        h=view['manifest_sha256']
        raw=(STORE/'objects'/h[:2]/h).read_bytes()
        require(sha(raw)==h,'historical manifest mismatch')
        doc=tomllib.loads(raw.decode())
        for name,dep in doc.get('dependencies',{}).items():
            if isinstance(dep,dict) and dep.get('package',name)==t['crate']:
                profiles.add((dep.get('default-features',dep.get('default_features',True)),
                              tuple(sorted(dep.get('features',[])))))
    if i in PROFILES:
        cfg=PROFILES[i]
        kind='selected_profile'
    elif len(profiles)==1:
        cfg=next(iter(profiles))
        kind='historical_direct_features'
    else:
        cfg=True,[]
        kind='new_default_probe'
    return dict(default=cfg[0],features=list(cfg[1]),origin=kind,prior_profiles=len(profiles))


def extract(path,digest,dest):
    raw=path.read_bytes()
    require(sha(raw)==digest and path.resolve()==path,'changed package')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
        files={}
        for item in archive:
            if item.isdir():continue
            require(item.isfile() and item.name.startswith(path.stem+'/') and
                    not set(item.name.split('/')) & {'','.','..'} and '\\' not in item.name,'indirect member')
            name=item.name.split('/',1)[1]
            # Cargo is invoked only from the independent sibling client. Preserve but never load
            # a dependency's local Cargo configuration as workspace configuration.
            require(name not in files and dest.name=='subject','unsafe package layout')
            b=archive.extractfile(item).read()
            files[name]=sha(b)
            target=dest/name
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as out:out.write(b)
    doc=tomllib.loads((dest/'Cargo.toml').read_text())
    require(doc['package']['name']+'-'+doc['package']['version']==path.stem and
            not any(k in doc for k in ('patch','replace','workspace')),'unsupported root manifest')
    def validate(x):
        if isinstance(x,dict):
            for key,val in x.items():
                if key in ('dependencies','build-dependencies','dev-dependencies') and isinstance(val,dict):
                    for entry in val.values():
                        if isinstance(entry,dict):
                            require(not {'git','path','registry','registry-index'} & set(entry),'external source')
                validate(val)
    validate(doc)
    return files


def environment(root):
    e={k:v for k,v in os.environ.items() if k in ('PATH','RUSTUP_HOME','HOME')}
    e.update(RUSTUP_TOOLCHAIN='nightly',CARGO_HOME=str(CACHE),CARGO_NET_OFFLINE='true',
        CARGO_HTTP_TIMEOUT='20',CARGO_NET_RETRY='1',TMPDIR=str(root),RUSTFLAGS='',MIRIFLAGS='',
        CARGO_BUILD_JOBS='3',CARGO_TERM_COLOR='never',CARGO_INCREMENTAL='0')
    return e


def manifest(name,cfg):
    require(re.fullmatch('[A-Za-z0-9_-]+',name) and type(cfg['default']) is bool,'invalid crate')
    f=json.dumps(cfg['features'])
    return ('[package]\nname="legal-pair"\nversion="0.0.0"\nedition="2021"\npublish=false\n'
            '[workspace]\n[dependencies]\n'+name+'={path="../subject",default-features='+
            str(cfg['default']).lower()+',features='+f+'}\n').encode()


def check_graph(task,side,root,graph):
    client=root/'client'; subject=root/'subject'
    nodes=keyed(graph['resolve']['nodes'],'id')
    packages=keyed(graph['packages'],'id')
    require(set(nodes)==set(packages),'unresolved package')
    top=graph['resolve']['root']
    require(Path(packages[top]['manifest_path'])==client/'Cargo.toml','client drift')
    require(len(nodes[top]['dependencies'])==1,'expected one subject')
    sub=nodes[top]['dependencies'][0]
    release=packages[sub]
    version=task['version' if side=='old' else 'reference_endpoint']
    require(release['name']==task['crate'] and release['version']==version
            and Path(release['manifest_path'])==subject/'Cargo.toml','subject mismatch')
    lock=tomllib.loads((client/'Cargo.lock').read_text())
    pins={(a['name'],a['version']):a['checksum'] for a in lock['package'] if a.get('source')==REGISTRY}
    cache,=(CACHE/'registry/cache').glob('index.crates.io-*')
    packages_used=[]
    def tag(k):
        return (packages[k]['name'],packages[k]['version'])
    for k,p in packages.items():
        versioned='{0}-{1}'.format(*tag(k))
        if k in (top,sub):
            require(p['source'] is None,'local package replaced')
            h=sha(Path(p['manifest_path']).read_bytes())
        else:
            require(p['source']==REGISTRY and tag(k) in pins,'unexpected external dependency')
            h=pins[tag(k)]
            source=cache/(versioned+'.crate')
            require(source.resolve()==source and sha(source.read_bytes())==h,'invalid registry bytes')
            with tarfile.open(source,mode='r:gz') as a:
                original=a.extractfile(versioned+'/Cargo.toml').read()
            actual=Path(p['manifest_path'])
            require(actual.resolve()==actual and actual.read_bytes()==original,'registry manifest changed')
        packages_used.append(dict(package=tag(k),digest=h,features=sorted(nodes[k]['features']),
                     requires=sorted(tag(v) for v in nodes[k]['dependencies']),
                     sources='registry' if p['source'] else 'path',
                     build_hooks=sorted({what for target in p['targets'] for what in target['kind']
                                         if what in ('custom-build','proc-macro')})))
    return sorted(packages_used,key=lambda p:p['package']),sorted(nodes[sub]['features'])


def resolve(t,side,path,h,cfg,destination,online=False):
    i=t['a_id']
    require(destination.resolve()==destination and PRIVATE in destination.parents,'private project output')
    dest=destination/i/side
    if (dest/'result.json').is_file():
        old=load(dest/'result.json')
        require(old['archive']==h and old['profile']==cfg,'previous resolution differs')
        if old['result']=='verified':return old
    dest.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        tree=extract(path,h,root/'subject')
        client=root/'client'
        (client/'src').mkdir(parents=True)
        (client/'Cargo.toml').write_bytes(manifest(t['crate'],cfg))
        (client/'src/main.rs').write_text('fn main() {}\n')
        env=environment(root)
        args=['cargo','metadata','--filter-platform',HOST,'--format-version','1']
        def command(cmd,network=False):
            return subprocess.run(cmd,cwd=client,env=dict(env,CARGO_NET_OFFLINE='false' if network else 'true'),
                          capture_output=True,timeout=150)
        res=command(args+['--offline'])
        fetched=False
        if res.returncode and online:
            res=command(args,True)
            fetched=True
        row=dict(a_id=i,side=side,archive=h,profile=cfg,tree=fingerprint(tree),
                 host=HOST,metadata_exit=res.returncode,online_retry=fetched,
                 result='unresolved',active=[],graph='',locked='',registry=None,metadata_only=[])
        if res.returncode:
            (dest/'stderr.txt').write_bytes(res.stderr)
        else:
            lock=(client/'Cargo.lock').read_bytes()
            graph,features=check_graph(t,side,root,json.loads(res.stdout))
            second=command(args+['--locked','--offline'])
            require(second.returncode==0 and (client/'Cargo.lock').read_bytes()==lock and
                    check_graph(t,side,root,json.loads(second.stdout))==(graph,features),'unstable platform graph')
            result=command(['cargo','tree','--target',HOST,'--edges','normal,build','--locked',
                            '--offline','--prefix','none','--format','{p}'])
            require(result.returncode==0,'target dependency tree failed')
            targets={tuple(line.split()[:2]) for line in result.stdout.decode().splitlines()}
            meta={(x['package'][0],'v'+x['package'][1]) for x in graph}
            # Cargo metadata can include edges missing from the platform's normal/build tree.
            # Keep both sets. A graph-only dependency must not be counted as selected.
            require(targets<=meta and (t['crate'],'v'+t['version' if side=='old' else 'reference_endpoint']) in targets
                    and ('legal-pair','v0.0.0') in targets, 'unknown or missing dependency')
            again=command(['cargo','tree','--target',HOST,'--edges','normal,build','--locked',
                             '--offline','--prefix','none','--format','{p}'])
            require(result.stdout==again.stdout and again.returncode==0,'tree changed')
            row['metadata_only']=[list(v) for v in sorted(meta-targets)]
            require((client/'Cargo.lock').read_bytes()==lock,'lock changed')
            row.update(result='verified',graph=fingerprint(graph),active=features,locked=sha(lock),
                       registry=sum(x['sources']=='registry' for x in graph))
            (dest/'Cargo.lock').write_bytes(lock)
            (dest/'Cargo.toml').write_bytes((client/'Cargo.toml').read_bytes())
            (dest/'graph.json').write_bytes(encoded(graph))
        (dest/'result.json').write_bytes(encoded(row))
        return row


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--online',action='store_true',help='permit Cargo registry access if the isolated cache lacks selected dependencies')
    p.add_argument('--batches',nargs='+')
    args=p.parse_args()
    require(probe()==load(HERE/'environment.json'),'toolchain drift')
    ts=endpoints()
    for i,r in queue().items():
        if args.batches and r['batch'] not in args.batches:continue
        t=ts[i]
        profile=choices(t)
        for side,path,h in archives(t):
            try:
                row=resolve(t,side,path,h,profile,WORK,args.online)
                print(i,side,row['result'],row['registry'],flush=True)
            except Exception as e:
                print(i,side,type(e).__name__,str(e)[:90],flush=True)
