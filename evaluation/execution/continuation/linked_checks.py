"""Sanity checks for statically matched projects. Only checksum-bound normal clients are accepted.

The evaluator uses fresh, isolated directories. Do not execute binaries supplied in the archives.
"""
from core import *
import argparse,json,subprocess,tempfile
from pathlib import PurePosixPath
from concurrent.futures import ThreadPoolExecutor
from unbound import data_for
from project_map import prior_controls,inspect_project
from catalog import HOST,archives,probe
from projects import CACHE,environment,extract,tomllib
from normal import collect as normal_pair,isolated
from observations import phase_result

D=CONTROL/'linked'
L=OUT/'P5.44'
# These IDs already passed both benign client roles on both releases in both independent rounds.
CASES=set('A-005 A-007 A-008 A-018 A-019 A-020 A-033 A-051 A-052 A-068 A-070 A-079 A-086 A-098 A-100 A-110 A-120'.split())
METADATA_ONLY={'A-016','A-046','A-050','A-071'}
OBS=[r for f in sorted((MAC/'batches').glob('P5.*/observations.csv')) for r in load(f)]

def selected():
    raw=load(CONTROL/'same-root.json')
    links=keyed(L/'links.csv','key')
    require(set(raw)==set(links),'unassigned metadata drift')
    used=prior_controls()
    affected={r['a_id'] for r in links.values() if r['binding']=='additional_pair' and r['existing_normal_observation']=='False'}
    require(affected==CASES|METADATA_ONLY,'unexpected project selection')
    specs={}
    for tag,r in raw.items():
        pair=(r['a_id'],r['side'],r['manifest'],r['lock'])
        require(tag==fingerprint([*pair,'same-member-identity']) and
                fingerprint(r['locations'])==links[tag]['locations_digest'],'unverified additional root')
        if pair[0] in affected:
            specs[pair]='additional' if links[tag]['binding']=='additional_pair' else 'registered'
    for i in sorted(affected):
        for r in original(i)['projects']:
            if r['layout']=='direct' and r['binding'] in ('old','reference') and r['lock_sha256']:
                pair=(i,r['binding'],r['manifest_sha256'],r['lock_sha256'])
                specs[pair]='registered'
    projects={}
    for key,source in sorted(specs.items()):
        if key in used:continue
        i,arm,h,k=key
        name=fingerprint([i,arm,h,k,'new-normal-context'])
        projects[name]=dict(a_id=i,side=arm,manifest=h,lock=k,origin=source,view=name)
    require(len(projects)==59 and len(set(projects))==59,'missing or duplicated project')
    return projects

def registered_hash(name,version):
    import locked as deps
    hashes=set()
    for loc in (deps.registry_index(),CACHE/'registry/index'/deps.registry_index().name):
        path=loc/'.cache'/deps.dep.index_key(name)
        if path.is_file():
            require(path.resolve()==path and path.stat().st_size<30000000,'non-local package index')
            for token in path.read_bytes().split(b'\0'):
                if not token.startswith(b'{'):continue
                v=json.loads(token)
                if (v['name'],v['vers'])==(name,version):hashes.add(v['cksum'])
    require(len(hashes)==1,'unverified local substitute')
    return hashes.pop()

def pin(name,version,digest,registry):
    require(re.fullmatch('[A-Za-z0-9_.+-]+',version) and re.fullmatch('[0-9a-f]{64}',digest),'invalid pin')
    item=dict(crate=name,version=version,sha256=digest,origin='missing')
    deps.dep.index_key(name)
    require(any(deps.dep.read_sparse(base,item)[0] for base in
                 (deps.registry_index(),CACHE/'registry/index'/deps.registry_index().name)),'unverified registry identity')
    require(registry.setdefault(digest,item)==item,'package checksum collision')
    orig=deps.REGISTRY.setdefault(digest,item)
    require(orig['crate']==name and orig['version']==version,'multiple identities for pin')

def prepare(spec,registry):
    i,arm=spec['a_id'],spec['side']
    require(i in CASES|METADATA_ONLY and arm in ('old','reference'),'unsupported case')
    get=blob if spec['origin']=='registered' else data_for
    manifest=get(spec['manifest'])
    lock=get(spec['lock'])
    doc=tomllib.loads(manifest.decode('utf-8-sig'))
    packages=tomllib.loads(lock.decode('utf-8-sig'))['package']
    t=TASKS[i]
    info=inspect_project(t,manifest,lock,'')
    require(info['binding']==arm and info['lock_state']=='linked' and info['dependency_source']=='path'
        and info['layout']=='direct','unconfirmed dependency binding')
    version=t['version' if arm=='old' else 'reference_endpoint']
    require(not doc['package'].get('build') and not doc.get('workspace') and 'build-dependencies' not in doc and
        not any(q.get('name') in ('control_public','control_private') for q in doc.get('bin',[])),
        'unexpected build configuration')
    target=doc['dependencies'][t['crate']]
    path=target.pop('path')
    replacements={path:'../subject'}
    extras=doc.pop('patch',{})
    require(set(extras)<={'crates-io'} and deps.dep.p4.clean_manifest(doc),'unsupported path or workspace')
    overrides=extras.get('crates-io',{})
    pins={}
    local={}
    for p in packages:
        name,v=p['name'],p['version']
        if p.get('source'):
            require(p['source']==REG,'unregistered source')
            pin(name,v,p['checksum'],registry)
            pins[name,v]=p['checksum']
        elif name in overrides:
            require(set(overrides[name])=={'path'},'unsupported replacement')
            oldpath=overrides[name]['path']
            require(PurePosixPath(oldpath).name==name+'-'+v and oldpath not in replacements,'ambiguous replacement name')
            digest=registered_hash(name,v)
            pin(name,v,digest,registry)
            local[name]=digest
            replacements[oldpath]='../supplement/'+name+'/subject'
            overrides[name]['path']=replacements[oldpath]
        else:
            require((name,v) in [(t['crate'],version),(doc['package']['name'],doc['package']['version'])],
                    'foreign local package')
    require(set(overrides)==set(local),'unresolved override')
    target['path']='../subject'
    if extras:doc['patch']=extras
    edited=manifest.decode('utf-8-sig')
    for before,after in replacements.items():
        edited,count=re.subn(r'(\bpath\s*=\s*)"'+re.escape(before)+'"',r'\1"'+after+'"',edited)
        require(count==1,'unconfirmed local path')
    require(tomllib.loads(edited)==doc,'relocation changed content')
    if doc['package'].get('autobins') is False:
        for kind in ('public','private'):
            edited+='\n[[bin]]\nname="control_'+kind+'"\npath="src/bin/control_'+kind+'.rs"\n'
    placeholder=doc.get('lib',{}).get('path','src/lib.rs') if 'lib' in doc else ''
    if placeholder:
        p=PurePosixPath(placeholder)
        require(not p.is_absolute() and '..' not in p.parts and p.suffix=='.rs' and '\\' not in placeholder
                and 'build.rs' not in p.parts and not placeholder.startswith('src/bin/control_'),'invalid stub')
    _,archive,h=next(a for a in archives(t) if a[0]==arm)
    require(archive.resolve()==archive and sha(archive.read_bytes())==h,'archive mismatch')
    clients={}
    if i in CASES:
        clients=normal_pair(i)
        prior=[x for x in OBS if x['a_id']==i]
        require(len(prior)==8 and all(x['compile']==x['miri']=='pass' and x['client_sha256']==sha(clients[x['role']])
                        for x in prior),'normal client not previously verified')
    return dict(**spec,archive_path=archive,archive=h,version=version,relocated=edited.encode(),
                locked=lock,pin_map=pins,overrides=local,empty_lib=placeholder,clients=clients)

def catalog():
    global deps,REG
    import locked as deps
    REG=deps.dep.p4.REGISTRY
    require(probe()==load(MAC/'environment.json'),'unverified local platform')
    registry={}
    items=[prepare(r,registry) for r in selected().values()]
    return items,registry

def archive_material(registry):
    material,sources=deps.dep.archive_catalog(registry,Path.home()/'.cargo/registry/cache'/deps.registry_index().name,STORE)
    for h in registry:
        if h in material:continue
        for base in [deps.SAVED,CACHE/'registry/cache'/deps.registry_index().name,CONTROL/'selected-pins']:
            path=base/deps.filename(h)
            if path.is_file():
                require(path.resolve()==path and sha(path.read_bytes())==h,'changed package cache')
                material[h]=path.read_bytes()
                sources[h]='verified_cache'
                break
    return material

def build_tree(root,item,material):
    client=root/'client'
    (client/'src/bin').mkdir(parents=True)
    tree=extract(item['archive_path'],item['archive'],root/'subject')
    verify=load(PRIVATE/'projects'/item['a_id']/item['side']/'result.json')
    require(verify['tree']==fingerprint(tree),'different unpacked release')
    require(deps.dep.p4.clean_manifest(tomllib.loads((root/'subject/Cargo.toml').read_text())),'nonlocal subject')
    inputs={'Cargo.toml':item['relocated'],'Cargo.lock':item['locked']}
    if item['empty_lib']:inputs[item['empty_lib']]=b''
    for role in ['public','private']:
        inputs['src/bin/control_'+role+'.rs']=item['clients'].get(role,b'')
    for name,b in inputs.items():
        q=client/name
        require(q.resolve()==q and client in q.parents,'unexpected client path')
        q.parent.mkdir(parents=True,exist_ok=True)
        with q.open('xb') as f:f.write(b)
    for name,h in item['overrides'].items():
        archive=root/deps.filename(h)
        require(h in material,'missing replacement source')
        archive.write_bytes(material[h])
        extract(archive,h,root/'supplement'/name/'subject')
    cache=deps.overlay(dict(pins=set(item['pin_map'].values())),root/'cargo',{},material)
    return tree,inputs,cache

def check_files(root,item,inputs,tree):
    require(all((root/'client'/f).read_bytes()==v for f,v in inputs.items())
        and all(sha((root/'subject'/n).read_bytes())==h for n,h in tree.items()),'build inputs changed')
    require(sha(inputs['Cargo.lock'])==item['lock'] and sha(item['archive_path'].read_bytes())==item['archive'],
            'lock or release changed')

def graph(o,root,item):
    packages=keyed(o['packages'],'id')
    nodes=keyed(o['resolve']['nodes'],'id')
    cid=o['resolve']['root']
    name=TASKS[item['a_id']]['crate']
    require(set(packages)==set(nodes) and Path(packages[cid]['manifest_path'])==root/'client/Cargo.toml','bad root')
    dep,=[k for k in nodes[cid]['dependencies']if packages[k]['name']==name]
    require(Path(packages[dep]['manifest_path'])==root/'subject/Cargo.toml' and
            packages[dep]['version']==item['version'],'wrong dependency')
    pins=set()
    local=set()
    for k,r in packages.items():
        if k in (cid,dep):continue
        if r['source']:
            require(r['source']==REG,'unexpected resolved registry')
            h=item['pin_map'][r['name'],r['version']]
            expected=root/'cargo/registry/src'/deps.registry_index().name/deps.filename(h)[:-6]/'Cargo.toml'
            require(Path(r['manifest_path'])==expected,'indirect metadata package')
            pins.add(h)
        else:
            ent=r['name']
            require(ent in item['overrides'] and Path(r['manifest_path'])==root/'supplement'/ent/'subject/Cargo.toml'
                and deps.filename(item['overrides'][ent])==ent+'-'+r['version']+'.crate','unverified replacement')
            local.add(ent)
    require(local==set(item['overrides']),'unselected local package')
    # Omit random temporary root prefixes. Keep package identity, features and resolved edges.
    def token(k):
        p=packages[k]
        return (p['name'],p['version'],p['source'] or ('root' if k==cid else 'subject' if k==dep else 'local'))
    identity=sorted((token(k),sorted(q['features']),sorted(token(x) for x in q['dependencies']))for k,q in nodes.items())
    return dict(resolved=fingerprint(identity),selected=sorted(pins),features=fingerprint(sorted(nodes[dep]['features'])))

def resolve(item,material,online):
    with tempfile.TemporaryDirectory() as d:
        root=Path(d).resolve()
        tree,inputs,cache=build_tree(root,item,material)
        for _ in range(1+len(item['pin_map'])):
            q=isolated(root,['metadata','--locked','--offline','--format-version','1','--filter-platform',HOST],
                       environment(root),100)
            check_files(root,item,inputs,tree)
            if q.returncode==0:break
            match=re.search(r'failed to download .([\w-]+) v([0-9a-zA-Z+._-]+)',q.stderr.decode(errors='replace'))
            if not match or match.groups() not in item['pin_map']:
                raise ValueError(('cargo-metadata '+q.stderr.decode(errors='replace')[:320]).replace(str(root),'<temp>'))
            h=item['pin_map'][match.groups()]
            require(h not in material,'unusable verified dependency')
            old=deps.SAVED
            try:
                deps.SAVED=CONTROL/'selected-pins'
                material[h]=deps.get(h,material,online)
            finally:
                deps.SAVED=old
            (cache/deps.filename(h)).write_bytes(material[h])
        require(q.returncode==0,'locked metadata unresolved')
        result=graph(json.loads(q.stdout),root,item)
        for h in result['selected']:
            require(h in material and sha(material[h])==h,'unverified selected dependency')
            pkg=deps.REGISTRY[h]
            expected=deps.dep.p4.manifest(material[h],pkg['crate'],pkg['version'])
            require((root/'cargo/registry/src'/deps.registry_index().name/deps.filename(h)[:-6]/'Cargo.toml').read_bytes()==expected,
                'changed dependency manifest')
        return result

def prepare_all(online=False,create=False):
    items,registry=catalog()
    material=archive_material(registry)
    print('views',len(items),'identities',len(registry),'already present',len(material),flush=True)
    resolved={}
    errors=0
    for item in items:
        loc=item['view']
        try:r=resolve(item,material,online)
        except (ValueError,RuntimeError,KeyError,subprocess.CalledProcessError) as ex:
            errors+=1
            print(item['a_id'],item['side'],loc[:10],str(ex)[:330],flush=True)
            continue
        resolved[loc]=r
    require(not errors,'unresolved project metadata '+str(errors))
    compare({D/'graphs.json':encoded(resolved)},create)
    print('resolved',len(resolved),len({h for r in resolved.values() for h in r['selected']}),'registry versions required',flush=True)
    return resolved

def configure(item):
    pair=item['clients']
    declared=sorted({s.decode() for b in pair.values() for s in re.findall(rb'feature\s*=\s*"([a-zA-Z0-9_-]+)"',b)})
    require(declared=={'A-005':['adapt','renamed'],'A-086':['next_api']}.get(item['a_id'],[]),
            'unrecognized adapter')
    active=declared if item['side']=='reference' else []
    if declared:
        require('features' not in tomllib.loads(item['relocated'].decode()),'unexpected adapter feature conflict')
        adjusted=item['relocated']+b'\n[features]\n'+b''.join(k.encode()+b'=[]\n' for k in declared)
        require(tomllib.loads(adjusted.decode())=={**tomllib.loads(item['relocated'].decode()),
                'features':{k:[] for k in declared}},'adapter changed non-feature data')
    else:adjusted=item['relocated']
    return dict(item,relocated=adjusted),active

def selected_graph(data,root,it,active):
    actual=graph(data,root,it)
    node=keyed(data['resolve']['nodes'],'id')[data['resolve']['root']]
    require(sorted(node['features'])==active,'root adapter mismatch')
    # Feature names added to the benign observer have no edges to dependency features.
    node['features']=[]
    return actual,graph(data,root,it)

def arm_result(item,turn,material,expected):
    i=item['a_id']
    loc=D/'observations'/item['view']/turn
    if (loc/'receipt.json').is_file():return load(loc/'receipt.json')
    require(i in CASES and set(item['clients'])=={'private','public'} and turn in ('a','b'),'not a reviewed benign pair')
    it,active=configure(item)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        tree,inputs,_=build_tree(root,it,material)
        flags=['--offline','--locked']+(['--features',','.join(active)] if active else [])
        evidence={}
        def run(cmd,name):
            try:
                r=isolated(root,cmd+flags,environment(root),360)
            except subprocess.TimeoutExpired:
                return dict(status='timeout',code=None)
            for k,b in [('stdout',r.stdout),('stderr',r.stderr)]:
                evidence[name+'.'+k]=b
            return dict(status='ok' if not r.returncode else 'nonzero',code=r.returncode,
                        stdout_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr))
        header=run(['metadata','--format-version','1','--filter-platform',HOST],'metadata')
        require(header['code']==0,'metadata no longer resolves')
        meta=json.loads(evidence['metadata.stdout'])
        actual,original=selected_graph(meta,root,it,active)
        require(original==expected,'adapter modified resolution')
        result=dict(view=item['view'],a_id=i,side=it['side'],turn=turn,source=it['archive'],
            env=fingerprint(load(MAC/'environment.json')),tree=fingerprint(tree),lock=it['lock'],
            client_manifest=sha(it['relocated']),features=active,stub=bool(it['empty_lib']),
            substitutes=sorted(it['overrides'].values()),metadata=header,active=actual,results={})
        for role in ['public','private']:
            cmd=['--quiet','--bin','control_'+role]
            action=dict(client=sha(it['clients'][role]),check=run(['check',*cmd],role+'-check'))
            if action['check']['code']==0:
                action['miri']=run(['miri','run',*cmd],role+'-miri')
            result['results'][role]=action
        check_files(root,it,inputs,tree)
        result['output_index']={n:sha(b) for n,b in evidence.items()}
        require(not loc.exists(),'partial result needs separate inspection')
        compare({loc/n:b for n,b in {**evidence,'receipt.json':encoded(result)}.items()},True)
        print(i,it['side'],turn,item['view'][:7],
          [(a['check']['code'],a.get('miri',{}).get('code'))for a in result['results'].values()],flush=True)
        return result

def collect_checks():
    items,registry=catalog()
    material=archive_material(registry)
    graphs=load(D/'graphs.json')
    require(set(graphs)=={q['view'] for q in items},'different projects')
    for r in graphs.values():
        require(all(h in material and sha(material[h])==h for h in r['selected']),'missing selected archive')
    def perform(it):
        first=arm_result(it,'a',material,graphs[it['view']])
        # Preserve any interpreter diagnostic as a single observation. Do not repeat it.
        if all(v.get('miri',{}).get('status') in (None,'ok') for v in first['results'].values()):
            arm_result(it,'b',material,graphs[it['view']])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(perform,[it for it in items if it['a_id'] in CASES]))

def verify_arm(item,turn,expected):
    it,active=configure(item)
    dest=D/'observations'/item['view']/turn
    require(dest.resolve()==dest,'redirected input')
    r=load(dest/'receipt.json')
    i=it['a_id']
    require((r['view'],r['a_id'],r['side'],r['turn'])==(it['view'],i,it['side'],turn) and
            r['source']==it['archive'] and r['env']==fingerprint(load(MAC/'environment.json')) and
            r['tree']==load(PRIVATE/'projects'/i/it['side']/'result.json')['tree'] and
            r['lock']==it['lock'] and r['client_manifest']==sha(it['relocated']) and r['features']==active and
            r['stub']==bool(it['empty_lib']) and r['substitutes']==sorted(it['overrides'].values()),'scope mismatch')
    require({f.name for f in dest.iterdir()}==set(r['output_index'])|{'receipt.json'} and
            all(f.resolve()==f and f.stat().st_nlink==1 and sha(f.read_bytes())==r['output_index'][f.name]
                for f in dest.iterdir() if f.name!='receipt.json'),'output set drift')
    require(phase_result(dest,r['metadata'],'metadata')=='pass','missing dependency proof')
    metadata=load(dest/'metadata.stdout')
    root=Path(metadata['workspace_root']).parent
    require(root.is_absolute() and Path(metadata['workspace_root'])==root/'client','bad root label')
    actual,original=selected_graph(metadata,root,it,active)
    require(actual==r['active'] and original==expected,'changed dependency graph')
    require(set(r['results'])=={'public','private'},'missing client')
    rows=[]
    for role,rec in r['results'].items():
        require(rec['client']==sha(it['clients'][role]),'client mismatch')
        c=phase_result(dest,rec['check'],role+'-check')
        m=phase_result(dest,rec.get('miri'),role+'-miri')
        require((c=='pass')==('miri' in rec),'invalid phase order')
        out=rec['miri']['stdout_sha256'] if m=='pass' else ''
        prior={x['stdout_sha256'] for x in OBS if x['a_id']==i and x['side']==it['side'] and x['role']==role}
        require(len(prior)==1,'ambiguous earlier normal output')
        rows.append(dict(a_id=i,side=it['side'],view=it['view'],run=turn,role=role,compile=c,miri=m,
                       matches_prior='yes' if out and out in prior else 'different' if out else 'absent',
                       client_sha256=rec['client'],output_sha256=out,receipt_sha256=fingerprint(r)))
    return rows

def review():
    resolved=load(D/'graphs.json')
    items,registry=catalog()
    require({it['view'] for it in items}==set(resolved),'project identities changed')
    fresh={p.name:sha(p.read_bytes()) for p in (CONTROL/'selected-pins').iterdir() if p.is_file()}
    active=set()
    proof=[]
    observations=[]
    required=set()
    for it in items:
        cfg=resolved[it['view']]
        require(set(cfg['selected'])<=set(it['pin_map'].values()),'pin not in lock')
        active.update(cfg['selected'])
        i=it['a_id']
        records=[]
        if i in CASES:
            a=verify_arm(it,'a',cfg)
            records+=a
            required.add((it['view'],'a'))
            if all(r['miri'] in ('pass','not_run') for r in a):
                b=verify_arm(it,'b',cfg)
                records+=b
                required.add((it['view'],'b'))
                require({r['receipt_sha256'] for r in a}.isdisjoint({r['receipt_sha256'] for r in b}),
                        'duplicate round')
        observations.extend(records)
        proof.append(dict(a_id=i,side=it['side'],view=it['view'],origin=it['origin'],
            registry_pins=len(it['pin_map']),selected_registry=len(cfg['selected']),
            local_substitutes=len(it['overrides']),observer_stub=bool(it['empty_lib']),observer_adapter=bool(configure(it)[1]),
            source_manifest=it['manifest'],lock=it['lock'],adjusted=sha(it['relocated']),
            release=it['archive'],resolved=cfg['resolved'],features=cfg['features'],normal_rows=len(records),
            historical_execution='not_established'))
    actual={(f.parent.parent.name,f.parent.name) for f in (D/'observations').glob('*/*/receipt.json')}
    require(actual==required,'unexpected observations')
    require(all(h in active and deps.filename(h)==n for n,h in fresh.items()),'unbound retrieved pin')
    counts=dict(registry_in_locks=len({h for it in items for h in it['pin_map'].values()}),
        replacements=len({h for it in items for h in it['overrides'].values()}),selected_registry=len(active),
        retrieved=len(fresh),retrieved_set=fingerprint(fresh),selected_set=fingerprint(sorted(active)))
    return proof,observations,counts

def render(proof,obs,pins):
    views=keyed(proof,'view')
    require(len(views)==59 and {p['a_id']for p in proof}==CASES|METADATA_ONLY,'project omission')
    grouped=defaultdict(list)
    for r in obs:
        require(r['a_id'] in CASES and r['side'] in ('old','reference') and r['view'] in views and
                all(r[k]==views[r['view']][k] for k in ('a_id','side')),'ineligible control')
        result={x['stdout_sha256'] for x in OBS if x['a_id']==r['a_id'] and x['client_sha256']==r['client_sha256']
            and x['role']==r['role'] and x['side']==r['side']}
        require(len(result)==1 and (r['miri']=='pass')==bool(r['output_sha256']) and
               (r['matches_prior']=='yes')==(r['output_sha256'] in result) and
               (r['compile']=='pass')==(r['miri']!='not_run'),'inconsistent normal result')
        grouped[r['view']].append(r)
    for h,t in views.items():
        part=grouped[h]
        require(h==fingerprint([t['a_id'],t['side'],t['source_manifest'],t['lock'],'new-normal-context'])
              and t['release']==TASKS[t['a_id']]['source_sha256' if t['side']=='old' else 'reference_sha256']
              and len(part)==int(t['normal_rows']) and t['historical_execution']=='not_established'
              and int(t['selected_registry'])<=int(t['registry_pins']),'metadata digest mismatch')
        if t['a_id'] in METADATA_ONLY:
            require(not part,'unexpected check for a disputed client')
            continue
        turns='a' if any(r['run']=='a' and r['miri'] not in ('pass','not_run') for r in part) else 'ab'
        require(len(part)==len(turns)*2 and {(r['run'],r['role'])for r in part}==
              {(k,role) for k in turns for role in ['public','private']},'missing observation')
        for role in ['public','private']:
            same={tuple(r[a] for a in ['client_sha256','output_sha256','miri','compile'])for r in part if r['role']==role}
            require(len(same)==1,'repeat changed')
    rows=[]
    for i in sorted(CASES|METADATA_ONLY):
        contexts=[x for x in proof if x['a_id']==i]
        part=[r for r in obs if r['a_id']==i]
        sets={s:len([x for x in contexts if x['side']==s])for s in ['old','reference']}
        rows.append(dict(a_id=i,phase=ROSTER[i]['phase'],**sets,
            extra=sum(t['origin']=='additional'for t in contexts),
            both_sides=all(sets.values()),build_contexts=len(contexts),normal_rows=len(part),
            compile_failed=sum(t['compile']=='failed' for t in part),miri_pass=sum(t['miri']=='pass' for t in part),
            same_as_prior=sum(t['matches_prior']=='yes'for t in part),
            result='metadata_only' if not part else 'compile_blocked' if any(t['compile']!='pass'for t in part)
                else 'disputed' if any(t['matches_prior']!='yes'for t in part) else
                'paired_normal' if all(sets.values()) else 'one_side_normal'))
    summary=dict(cases=len(rows),resolved_views=len(views),new_views=sum(r['origin']=='additional'for r in proof),
        new_normal_contexts=sum(int(r['normal_rows'])>0 for r in proof),normal_cases=len(CASES),
        metadata_only_cases=len(METADATA_ONLY),normal_observations=len(obs),results=dict(Counter(r['result'] for r in rows)),
        checks=dict(Counter(r['compile']for r in obs)),miri=dict(Counter(r['miri']for r in obs)),
        aligned=sum(r['matches_prior']=='yes'for r in obs),source_confirmed=0,technical=0,approved=0)
    return {'locked-projects.csv':table(proof),'locked-records.csv':table(obs),'linked-result.csv':table(rows),
            'source-pins.json':encoded(pins),'linked-summary.json':encoded(summary)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--prepare',action='store_true')
    p.add_argument('--online',action='store_true')
    p.add_argument('--collect',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require((not a.online or a.prepare) and (a.private or not(a.prepare or a.collect or a.create)),
            'private evidence required')
    if a.prepare:prepare_all(a.online,a.create)
    if a.collect:collect_checks()
    if not a.prepare or a.collect:
        data=review() if a.private else (load(L/'locked-projects.csv'),load(L/'locked-records.csv'),load(L/'source-pins.json'))
        output(44,render(*data),a.create)
        print(load(L/'linked-summary.json'))
