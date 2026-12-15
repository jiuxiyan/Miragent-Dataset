"""Recover Cargo-selected inputs for the previously blocked direct historical locks, without compiling."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from catalog import EX, HERE, HOST, PRIVATE, STORE, compare, encoded, fingerprint, keyed, load, probe, require, sha, table
from projects import CACHE
sys.path.insert(0,str(EX/'next/remaining/dependencies'))
import audit as dep
from importlib.util import spec_from_file_location, module_from_spec
spec=spec_from_file_location('p524_registry',EX/'bulk/deps/recheck.py')
registry_module=module_from_spec(spec)
spec.loader.exec_module(registry_module)
REGISTRY=keyed(dep.BASE/'dependencies.csv','sha256')
OLD=keyed(EX/'bulk/deps/views.csv','view')
BINS=Path.home()/'.rustup/toolchains/nightly-aarch64-apple-darwin/bin'
SAVED=PRIVATE/'historical-deps'
OUT=HERE/'dependencies'


@lru_cache(maxsize=1)
def registry_index():
    # Public receipt checks never need a local Cargo installation.
    candidates=list((Path.home()/'.cargo/registry/index').glob('index.crates.io-*'))
    require(len(candidates)==1 and candidates[0].is_dir(),'controlled rebuild requires a unique Cargo index')
    return candidates[0]


def filename(h):
    row=REGISTRY[h]
    require(re.fullmatch('[A-Za-z0-9_.+-]+',row['version']),'bad version')
    dep.index_key(row['crate'])
    return row['crate']+'-'+row['version']+'.crate'


def get(h,material,online):
    p=REGISTRY[h]
    if h in material:return material[h]
    for base in (SAVED,CACHE/'registry/cache'/registry_index().name):
        f=base/filename(h)
        if f.is_file():
            require(not f.is_symlink() and sha(f.read_bytes())==h,'archive checksum changed')
            return f.read_bytes()
    require(online,'missing macOS dependency '+filename(h))
    url='https://static.crates.io/crates/'+p['crate']+'/'+filename(h)
    data=subprocess.check_output(['curl','--proto','=https','-fsS','--max-time','60','--max-filesize','50000000',
                                  '--retry','3','--retry-all-errors',url],timeout=280)
    require(sha(data)==h,'unexpected archive')
    dep.p4.manifest(data,p['crate'],p['version'])
    SAVED.mkdir(parents=True,exist_ok=True)
    (SAVED/filename(h)).write_bytes(data)
    print('verified',filename(h),flush=True)
    return data


def overlay(item,home,extra,material):
    out=home/'registry/index'/registry_index().name
    out.mkdir(parents=True)
    shutil.copyfile(registry_index()/'config.json',out/'config.json')
    dest=home/'registry/cache'/registry_index().name
    dest.mkdir(parents=True)
    for h in sorted(item['pins']):
        p=REGISTRY[h]
        relative=Path('.cache')/dep.index_key(p['crate'])
        f=out/relative
        if not f.exists():
            f.parent.mkdir(parents=True,exist_ok=True)
            origin=next((z/relative for z in [registry_index(),CACHE/'registry/index'/registry_index().name] if (z/relative).is_file()),None)
            f.write_bytes(origin.read_bytes() if origin else b'\x03\x02\x00\x00\x00etag: "offline"\x00')
        if not dep.read_sparse(out,p)[0]:
            other,_=dep.read_sparse(CACHE/'registry/index'/registry_index().name,p)
            require((h in extra or other) and f.read_bytes().endswith(b'\0'),'unavailable registry metadata')
            line=extra[h]['line'] if h in extra else json.dumps(other,separators=(',',':'))
            with f.open('ab') as stream:
                stream.write(p['version'].encode()+b'\0'+line.encode()+b'\0')
        require(dep.read_sparse(out,p)[0],'invalid index overlay')
        if h in material:(dest/filename(h)).write_bytes(material[h])
    return dest


def relocate(item):
    doc=dep.p4.toml(item['raw'])
    entry=doc['dependencies'][item['name']]
    path=entry.pop('path')
    require(dep.p4.clean_manifest(doc) and dep.p4.clean_manifest(dep.p4.toml(item['subject'])),'foreign configuration')
    entry['path']='../subject'
    body,count=re.subn(r'(\bpath\s*=\s*)"'+re.escape(path)+'"',r'\1"../subject"',item['raw'].decode('utf-8-sig'))
    require(count==1 and dep.p4.toml(body.encode())==doc,'unexpected relocation')
    return body.encode()


def examine(item,extra,material,online):
    v=item['v']
    tag=v['view_sha256'][:12]
    old=item['baseline'] if 'baseline' in item else OLD[tag]
    require(old['a_id']==v['a_id'] and old['lock_sha256']==sha(item['lock']) and
            v['layout']=='direct' and v['binding'] in ('old','reference'),'bad historical selection')
    pins={(REGISTRY[h]['crate'],REGISTRY[h]['version']):h for h in item['pins']}
    with tempfile.TemporaryDirectory() as work:
        base=Path(work).resolve()
        require(not any((d/'.cargo'/c).exists() for d in base.parents for c in ('config','config.toml')),'ambient config')
        project=base/'project'
        home=base/'home'
        cache=overlay(item,home,extra,material)
        body=relocate(item)
        dep.p4.place_manifest(project,body)
        dep.p4.place_manifest(base/'subject',item['subject'])
        (project/'Cargo.lock').write_bytes(item['lock'])
        env={'PATH':str(BINS)+':/usr/bin:/bin','HOME':str(base),'CARGO_HOME':str(home),
             'CARGO_NET_OFFLINE':'true','RUSTC':str(BINS/'rustc')}
        def run(args):
            for _ in range(len(pins)+1):
                p=subprocess.run([str(BINS/'cargo'),*args,'--offline','--locked'],cwd=project,
                                 env=env,capture_output=True,timeout=90)
                require((project/'Cargo.lock').read_bytes()==item['lock'] and (project/'Cargo.toml').read_bytes()==body,
                        'input changed')
                if not p.returncode:return p.stdout
                msg=p.stderr.decode(errors='replace')
                hit=re.search(r'failed to download .([\w-]+) v([0-9a-zA-Z+._-]+)',msg)
                require(hit and hit.groups() in pins,msg[:220])
                h=pins[hit.groups()]
                dst=cache/filename(h)
                require(not dst.exists(),'cannot use existing archive')
                dst.write_bytes(get(h,material,online))
            raise ValueError('exhausted locked pins')
        data=json.loads(run(['metadata','--format-version','1','--filter-platform',HOST]))
        raw=run(['tree','--target',HOST,'--edges','normal,build','--prefix','none','--format','{p}'])
        tree={tuple(x.split()[:2]) for x in raw.decode().splitlines()}
        pkg=keyed(data['packages'],'id')
        nodes=keyed(data['resolve']['nodes'],'id')
        root=data['resolve']['root']
        sub,=[k for k in nodes[root]['dependencies'] if pkg[k]['name']==item['name']]
        require(set(pkg)==set(nodes) and {k for k,p in pkg.items() if not p['source']}=={root,sub} and
                Path(pkg[root]['manifest_path'])==project/'Cargo.toml' and
                Path(pkg[sub]['manifest_path'])==base/'subject/Cargo.toml' and
                pkg[sub]['version']==old['locked_version'],'wrong historical endpoint')
        require(tree<={(p['name'],'v'+p['version']) for p in pkg.values()} and
                (item['name'],'v'+old['locked_version']) in tree,'normal/build tree drift')
        active=set()
        meta=set()
        for p in pkg.values():
            if not p['source']:continue
            pair=(p['name'],p['version'])
            h=pins[pair]
            f=home/'registry/src'/registry_index().name/(filename(h)[:-6])/'Cargo.toml'
            b=(cache/filename(h)).read_bytes()
            require(p['source']==dep.p4.REGISTRY and sha(b)==h and Path(p['manifest_path'])==f and
                    dep.p4.manifest(b,*pair)==f.read_bytes(),'dependency identity')
            meta.add(h)
            if (pair[0],'v'+pair[1]) in tree:active.add(h)
        record=dict(a_id=v['a_id'],side=v['binding'],view=tag,source_manifest_sha256=sha(item['raw']),
                    relocated_sha256=sha(body),lock_sha256=sha(item['lock']),locked_version=old['locked_version'],
                    previous=old['result'],metadata_registry=len(meta),normal_build=len(active),
                    metadata_only=len(meta-active),recovered_selected=len(active&item['holes']),
                    features_sha256=fingerprint(sorted(nodes[sub]['features'])),
                    active_sha256=fingerprint(sorted(active)),result='locked_graph_verified')
        return record,meta,active


def collect(online):
    require(probe()==load(HERE/'environment.json'),'wrong host')
    extra=registry_module.supplements(keyed(registry_module.UNION,'sha256'))
    material,_=dep.archive_catalog(REGISTRY,Path.home()/'.cargo/registry/cache'/registry_index().name,STORE)
    rows=[]
    selected=set()
    queried=set()
    for item in dep.blocked_views(STORE,REGISTRY):
        if item['v']['metadata']!='registry_missing':continue
        out,meta,pins=examine(item,extra,material,online)
        rows.append(out)
        selected.update(pins)
        queried.update(meta)
        print(out['a_id'],out['side'],len(meta),len(pins),flush=True)
    return rows,[dict(sha256=h,crate=REGISTRY[h]['crate'],version=REGISTRY[h]['version'],
                      prior=REGISTRY[h]['origin'],selected='normal_build' if h in selected else 'metadata_only')
                 for h in sorted(queried)]


def verify(rows,pins,create=False):
    require({x['view'] for x in rows}=={h for h,r in OLD.items() if r['p4']=='registry_missing'} and
            len(rows)==9,'wrong historical set')
    for x in rows:
        r=OLD[x['view']]
        require(x['a_id']==r['a_id'] and x['lock_sha256']==r['lock_sha256'] and x['side']==r['binding']
                and x['previous']==r['result'] and int(x['metadata_registry'])==int(x['normal_build'])+
                int(x['metadata_only']) and x['result']=='locked_graph_verified','scope drift')
    require(len(pins)==len(keyed(pins,'sha256')) and all(p['prior']==REGISTRY[p['sha256']]['origin'] and
           p['crate']==REGISTRY[p['sha256']]['crate'] and p['version']==REGISTRY[p['sha256']]['version']
           for p in pins),'historical inventory drift')
    info=dict(views=len(rows),unblocked=sum(r['previous']=='package_bytes_absent' for r in rows),
              metadata=len(pins),normal_build=sum(r['selected']=='normal_build' for r in pins),
              absent_before=sum(p['prior']=='missing' and p['selected']=='normal_build' for p in pins),
              not_direct=sorted(set(OLD)-{x['view'] for x in rows}))
    compare({OUT/'original.csv':table(rows),OUT/'original-pins.csv':table(pins),
             OUT/'original.json':encoded(info)},create)
    print(info)


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    for name in ['private','create','online']:arg.add_argument('--'+name,action='store_true')
    opt=arg.parse_args()
    require(opt.private or not (opt.online or opt.create),'private inputs needed')
    inputs=collect(opt.online) if opt.private else (load(OUT/'original.csv'),load(OUT/'original-pins.csv'))
    verify(*inputs,create=opt.create)
