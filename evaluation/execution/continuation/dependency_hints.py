"""Check the 11 local package hints for A-115. Only Cargo metadata is requested, without any code build."""
from core import *
from catalog import probe,archives,HOST
from linked_checks import registered_hash
from projects import tomllib,environment
import argparse,tempfile,json
from pathlib import PurePosixPath
from normal import isolated

I='A-115'
LOC=CONTROL/'declared-hints'
OUTCOME=OUT/'P5.45'

def packages(online):
    import locked as deps
    ix=original(I)
    v,=ix['projects']
    require(v['binding']=='old_hint' and not v['lock_sha256'],'scope changed')
    raw=blob(v['manifest_sha256'])
    doc=tomllib.loads(raw.decode('utf-8-sig'))
    t=TASKS[I]
    require(set(doc)=={'package','dependencies','patch','bin'} and
         set(doc['dependencies'])=={t['crate']} and not doc['package'].get('build'),'unsupported manifest')
    root=doc['dependencies'][t['crate']]['path']
    require(PurePosixPath(root).name==t['crate']+'-'+t['version'],'uncertain prior version')
    repl=doc['patch']['crates-io']
    require(len(repl)==11 and set(doc['patch'])=={'crates-io'},'local declaration mismatch')
    registry={}
    edits={root:'../subject'}
    doc['dependencies'][t['crate']]['path']='../subject'
    for k,z in sorted(repl.items()):
        leaf=PurePosixPath(z['path']).name
        require(leaf.startswith(k+'-') and set(z)=={'path'} and z['path'] not in edits,'indeterminate package hint')
        version=leaf[len(k)+1:]
        require(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version),'not an exact path hint')
        h=registered_hash(k,version)
        item=dict(crate=k,version=version,sha256=h,origin='missing')
        deps.REGISTRY.setdefault(h,item)
        registry[h]=item
        edits[z['path']]='../observed/'+k
        z['path']=edits[z['path']]
    adjusted=raw.decode('utf-8-sig')
    for old,new in edits.items():
        adjusted,n=re.subn(r'(\bpath\s*=\s*)"'+re.escape(old)+'"',r'\1"'+new+'"',adjusted)
        require(n==1,'path occurrence mismatch')
    require(tomllib.loads(adjusted)==doc,'changed non-path metadata')
    material,locations=deps.dep.archive_catalog(registry,Path.home()/'.cargo/registry/cache'/deps.registry_index().name,STORE)
    prior=deps.SAVED
    try:
        deps.SAVED=LOC/'packages'
        for h in sorted(registry):
            if h not in material:material[h]=deps.get(h,material,online)
    finally:deps.SAVED=prior
    manifests={item['crate']:deps.dep.p4.manifest(material[h],item['crate'],item['version']) for h,item in registry.items()}
    return v,registry,manifests,adjusted.encode()

def one(side,archive,h,registry,manifests,root_manifest):
    import locked as deps
    t=TASKS[I]
    version=t['version' if side=='old'else 'reference_endpoint']
    content=archive.read_bytes()
    require(sha(content)==h and archive.resolve()==archive,'source mismatch')
    manifest=deps.dep.p4.manifest(content,t['crate'],version)
    require(deps.dep.p4.clean_manifest(tomllib.loads(manifest.decode())) and
            all(deps.dep.p4.clean_manifest(tomllib.loads(a.decode())) for a in manifests.values()),'foreign source fields')
    names={(r['crate'],r['version']):h for h,r in registry.items()}
    with tempfile.TemporaryDirectory() as td:
        root=Path(td).resolve()
        deps.dep.p4.place_manifest(root/'client',root_manifest)
        deps.dep.p4.place_manifest(root/'subject',manifest)
        for name,b in manifests.items():deps.dep.p4.place_manifest(root/'observed'/name,b)
        # Only registry index metadata and blank targets enter this temporary directory.
        deps.overlay(dict(pins=set(registry)),root/'cargo',{}, {})
        first=isolated(root,['metadata','--offline','--format-version','1','--filter-platform',HOST],environment(root),90)
        require(first.returncode==0,'no offline metadata solution '+side)
        lock=(root/'client/Cargo.lock').read_bytes()
        second=isolated(root,['metadata','--offline','--locked','--format-version','1','--filter-platform',HOST],environment(root),90)
        require(second.returncode==0 and first.stdout==second.stdout and (root/'client/Cargo.lock').read_bytes()==lock,
            'generated resolution changed')
        data=json.loads(second.stdout)
        pkg=keyed(data['packages'],'id')
        nodes=keyed(data['resolve']['nodes'],'id')
        client=data['resolve']['root']
        dep,=[x for x in nodes[client]['dependencies'] if pkg[x]['name']==t['crate']]
        require(pkg[dep]['version']==version and Path(pkg[dep]['manifest_path'])==root/'subject/Cargo.toml',
                'wrong endpoint')
        selected=set()
        for key,q in pkg.items():
            if key in (client,dep):continue
            require(not q['source'] and Path(q['manifest_path'])==root/'observed'/q['name']/'Cargo.toml',
                    'unconfirmed substitution')
            selected.add(names[q['name'],q['version']])
        return lock,selected

def rebuild(online,create):
    require(probe()==load(MAC/'environment.json'),'host drift')
    v,registry,manifests,body=packages(online)
    rows=[]
    for side,path,h in archives(TASKS[I]):
        # The old arm follows a path hint. The reference is a separate comparison only.
        lock,selected=one(side,path,h,registry,manifests,body)
        again,selected_2=one(side,path,h,registry,manifests,body)
        require(lock==again and selected==selected_2,'separate resolutions differ')
        compare({LOC/(side+'.lock'):lock},create)
        graph=tomllib.loads((PRIVATE/'projects'/I/side/'Cargo.lock').read_text())['package']
        byname={x['name'] for x in graph}
        exact={(x['name'],x['version']) for x in graph}
        rows.append(dict(a_id=I,side=side,scope='old_path_hint' if side=='old'else 'new_comparison',
           original_lock=False,declared=len(registry),matching_primary_names=sum(p['crate'] in byname for p in registry.values()),
           matching_primary_versions=sum((p['crate'],p['version']) in exact for p in registry.values()),
           registry_metadata_verified=len(manifests),selected=len(selected),selection=fingerprint(sorted(selected)),
           archived_manifest=v['manifest_sha256'],temporary_manifest=sha(body),generated_lock=sha(lock),
           repeated_roots=2,code_executed=False,historical_use_verified=False))
    return rows

def validate(rows):
    require(len(rows)==2 and {r['side']for r in rows}=={'old','reference'} and
           all(r['a_id']==I and str(r['historical_use_verified'])==str(r['code_executed'])==str(r['original_lock'])=='False'
            and int(r['registry_metadata_verified'])==int(r['declared'])==11 and int(r['repeated_roots'])==2
            and int(r['selected'])<=11 for r in rows),'invalid hints')
    return {'dependency-hints.csv':table(rows)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['create','private','online']:p.add_argument('--'+k,action='store_true')
    a=p.parse_args()
    require(a.private or not(a.create or a.online),'private inputs required')
    rows=rebuild(a.online,a.create) if a.private else load(OUTCOME/'dependency-hints.csv')
    output(45,validate(rows),a.create)
    print([r['selected'] for r in rows])
