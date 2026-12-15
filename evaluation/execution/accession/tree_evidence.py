"""Compare full release trees, Cargo resolution and archived build inputs. Read-only. No build or patch execution."""
from register import *
from intake import gate
from projects import WORK,tomllib,archives,REGISTRY
import shlex
from readset import BLANK
from pathlib import PurePosixPath
import tarfile,io,copy

ROWS=keyed(view(58,'active.csv'),ids=IDS)
FOCUS=[i for i,r in ROWS.items()if r['release_scope']=='same_record_full']
CONTROL_FILES={'Cargo.toml','Cargo.toml.orig','Cargo.lock','.cargo_vcs_info.json'}

def tree_info(i,path,digest,commits,version):
    raw=original_bytes(path)
    require(sha(raw)==digest,'different package')
    m={};content={}
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')as z:
        for t in z:
            if t.isdir():continue
            root,k=t.name.split('/',1)
            require(root==path.stem and k not in m and t.isfile()and not set(k.split('/'))&{'','.','..'}and '\\'not in k,'ambiguous path')
            data=z.extractfile(t).read()
            m[k]=sha(data)
            if k in CONTROL_FILES:content[k]=data
    doc=tomllib.loads(content['Cargo.toml'].decode())
    require(doc['package']['name']==TASKS[i]['crate']and doc['package']['version']==version,'incorrect release')
    doc['package']['version']='<release>'
    info=json.loads(content.get('.cargo_vcs_info.json',b'{}')).get('git',{})
    tag=info.get('sha1','')
    require(not tag or re.fullmatch('[0-9a-f]{40}',tag),'unrecognized checkout metadata')
    relation='absent'if not tag else 'marked_dirty'if info.get('dirty')else 'registered'if tag in commits else 'other'
    return m,doc,relation

def graph_info(i,side,m,version,h):
    folder=WORK/i/side
    profile=load(folder/'result.json')
    graph=load(folder/'graph.json')
    lock=original_bytes(folder/'Cargo.lock')
    client=original_bytes(folder/'Cargo.toml')
    require(profile['archive']==h and profile['tree']==fingerprint(m) and profile['locked']==sha(lock)
        and profile['graph']==fingerprint(graph)and profile['a_id']==i and profile['side']==side,'graph binding')
    cfg=tomllib.loads(client.decode())['package']
    root=(cfg['name'],cfg['version'])
    sub=(TASKS[i]['crate'],version)
    locked=tomllib.loads(lock.decode())
    pkgs=locked['package']
    keys={(p['name'],p['version']):p for p in pkgs}
    nodes={tuple(g['package']):g for g in graph}
    require(len(keys)==len(pkgs)and len(nodes)==len(graph)and set(nodes)<=set(keys)
         and root!=sub and {root,sub}<=set(nodes)and nodes[root]['requires']==[list(sub)],'unbound graph node')
    for key,node in nodes.items():
        require(all(tuple(k)in nodes for k in node['requires']),'dangling edge')
        if key in {sub,root}:
            require('source'not in keys[key]and node['sources']=='path'and node['digest']==(m['Cargo.toml']if key==sub else sha(client)),
                    'wrong local node')
        else:
            require(node['sources']=='registry'and keys[key].get('source')==REGISTRY and
                    keys[key]['checksum']==node['digest'],'registry mismatch')
    canonical=copy.deepcopy(locked)
    for k in canonical['package']:
        if (k['name'],k['version'])==sub and 'source'not in k:k['version']='<release>'
        if (k['name'],k['version'])==root:
            k['dependencies']=[sub[0]+' <release>' if s==' '.join(sub)else s for s in k.get('dependencies',[])]
    reg=[p for p in graph if p['sources']=='registry']
    subject={k:v for k,v in nodes[sub].items()if k not in {'package','digest'}}
    return profile,sha(client),fingerprint(canonical),fingerprint(reg),fingerprint(subject),len(reg),subject

def declared_local_files(raw,root,target,m):
    # Walk the authenticated subject archive only. Never resolve an archived path on this computer.
    base=root.parent/'client'
    require(root.is_absolute()and '..'not in root.parts and root.name=='subject'and '..'not in target.parts
        and base/'target'in target.parents,'unexpected root')
    src={}
    matches=0
    directories={p for n in m for p in PurePosixPath(n).parents}
    for line in raw.decode().splitlines():
        filename,delimiter,body=line.partition(': ')
        if not delimiter or Path(filename)!=target:continue
        matches+=1
        for item in shlex.split(body):
            x=base/item
            require(root in x.parents,'not a subject input')
            parts=[]
            for q in x.relative_to(root).parts:
                if q=='..':
                    require(parts and PurePosixPath(*parts)in directories,'outside authenticated directory')
                    parts.pop()
                else:
                    if parts:require(PurePosixPath(*parts)in directories,'unverified directory')
                    parts.append(q)
            name='/'.join(parts)
            require(name in m,'unregistered input')
            src[name]=m[name]
    require(matches==1 and src,'missing or ambiguous target')
    return src

def events(i,side,turn,m,profile,subject):
    base=PRIVATE/'compiler-reads'/turn/i/side
    r=load(base/'result.json')
    require(r['env']==load(MAC/'baseline.json')['environment']and r['package']==profile['archive'] and
      r['tree']==profile['tree']and r['lock']==profile['locked']and r['client']==sha(BLANK)and
      r['side']==side and r['a_id']==i and not r['generated'],'receipt identity')
    ok=r['status']=='source_verified'
    require(ok==(r['compiler_exit']==0) and set(r['evidence'])=={'stderr.txt','cargo.jsonl'}|({'compiler.d'}if ok else set()),
       'missing build evidence')
    data={}
    for k,h in r['evidence'].items():
        data[k]=original_bytes(base/k)
        require(sha(data[k])==h,'event stream changed')
    ev=list(map(json.loads,data['cargo.jsonl'].splitlines()))
    require(ev[-1]['reason']=='build-finished' and ev[-1]['success']==ok,'receipt status')
    arts=[v for v in ev if v['reason']=='compiler-artifact']
    require(not any(v['fresh']for v in arts),'unverified cached input')
    reg=[]
    for x in arts:
        if x['package_id'].startswith('registry+'):
            reg.append((x['package_id'],x['features'],x['target']['kind'],x['target']['name'],x['profile']))
    reg=sorted(reg,key=fingerprint)
    signature=None;files={}
    if ok:
        sub,=[v for v in arts if Path(v['manifest_path']).parent.name=='subject' and 'custom-build'not in v['target']['kind']]
        home=Path(sub['manifest_path']).parent
        target,=[Path(k)for k in sub['filenames']if k.endswith('.rmeta')]
        require(home.parent/'client'/'target'in target.parents and home.is_absolute() and
                sorted(sub['features'])==subject['features']==profile['active'],'feature or target mismatch')
        files=declared_local_files(data['compiler.d'],home,target,m)
        require(files==r['files']and Path(sub['target']['src_path']).relative_to(home).as_posix()in files,'read set')
        signature=fingerprint([sub['profile'],sub['features'],{k:v for k,v in sub['target'].items()if k!='src_path'},
                    Path(sub['target']['src_path']).relative_to(home).as_posix()])
    else:require(not r['files'],'failed build credited')
    return dict(ok=ok,files=files,profile=signature,registry=fingerprint(reg)),fingerprint(r)

def verify_side(i,side,path,h,commits):
    version=TASKS[i]['version'if side=='old'else 'reference_endpoint']
    m,doc,tag=tree_info(i,path,h,commits,version)
    profile,client,lock,registry,features,amount,subject=graph_info(i,side,m,version,h)
    a,b=[events(i,side,turn,m,profile,subject)for turn in ('a','b')]
    require(a[0]==b[0]and a[1]!=b[1],'two independent builds required')
    return dict(tree=m,manifest=doc,vcs=tag,client=client,lock=lock,registry=registry,effective=features,
                count=amount,events=a[0],raw=fingerprint([a[1],b[1]]),config=profile['profile'])

def changed(first,second):
    return {k for k in set(first)|set(second)if first.get(k)!=second.get(k)}

def inspect(i,commits):
    by={k:verify_side(i,k,p,h,commits)for k,p,h in archives(TASKS[i])}
    a,b=by['old'],by['reference']
    require(a['client']==b['client']and a['config']==b['config'],'different client or profile request')
    delta=changed(a['tree'],b['tree'])
    src={n for n in delta if n.startswith('src/')and n.endswith('.rs')}
    remaining=delta-src-CONTROL_FILES
    docs={n for n in remaining if n.endswith('.md')}
    tests={n for n in remaining if n.startswith('tests/')}
    require(not docs&tests,'classification overlap')
    controls=delta&CONTROL_FILES
    cfg=changed(a['manifest'],b['manifest'])
    fields=changed(a['manifest']['package'],b['manifest']['package'])
    x,y=a['events'],b['events']
    ok=x['ok']and y['ok']
    ma,mb=x['files'],y['files']
    used=changed(ma,mb)
    require(set(ma)==set(mb)and used<=delta and len(src)==int(ROWS[i]['exact_files'])and
           len(used&src)==int(ROWS[i]['read_on_both']),'unexpected compiler scope')
    return dict(a_id=i,old_files=len(a['tree']),reference_files=len(b['tree']),changes=len(delta),
         src_rs=len(src),packaging=len(controls),tests=len(tests),markdown=len(docs),
         other=len(remaining-tests-docs),build_rs_changed=int('build.rs'in delta),
         package_lock_changed=int('Cargo.lock'in delta),manifest_sections=' '.join(sorted(cfg)),
         package_fields=' '.join(sorted(fields)),same_canonical_lock=int(a['lock']==b['lock']),
         same_selected_registry=int(a['registry']==b['registry']),same_subject_selection=int(a['effective']==b['effective']),
         registry_count_old=a['count'],registry_count_reference=b['count'],old_vcs=a['vcs'],reference_vcs=b['vcs'],
         both_main_built=int(ok),main_input_paths=len(ma),main_changed_inputs=len(used),
         main_delta_outside_src=len(used-src),changed_unread=len(src-used),
         same_compiler_target=int(ok and x['profile']==y['profile']),same_compiler_registry=int(ok and x['registry']==y['registry']),
         release_pair=fingerprint([a['tree'],b['tree']]),profile_pair=fingerprint(
             [[v['client'],v['lock'],v['registry'],v['effective'],v['config']]for v in (a,b)]),
         four_receipts=fingerprint([a['raw'],b['raw']]),calibrated=0,admitted=0)

def render(rows):
    require([v['a_id']for v in rows]==FOCUS and len(FOCUS)==18,'incorrect scope')
    labels=defaultdict(list)
    for d in rows:
        i=d['a_id'];n=lambda key:int(d[key])
        require(n('changes')==sum(n(k)for k in ('src_rs','packaging','tests','markdown','other'))and
             0<n('changes')<=n('old_files')+n('reference_files')and
             n('src_rs')==int(ROWS[i]['exact_files'])==n('main_changed_inputs')-n('main_delta_outside_src')+n('changed_unread')
             and n('main_changed_inputs')-n('main_delta_outside_src')==int(ROWS[i]['read_on_both'])
             and bool(n('main_input_paths'))==bool(n('both_main_built'))and
             all(re.fullmatch('[0-9a-f]{64}',d[k])for k in ('release_pair','profile_pair','four_receipts'))and
             not n('calibrated')and not n('admitted'),'unexpected comparison')
        for k in ('same_canonical_lock','same_selected_registry','same_subject_selection','same_compiler_registry',
                  'same_compiler_target','both_main_built','build_rs_changed','package_lock_changed'):
            require(n(k)in (0,1),'invalid outcome')
            if n(k):labels[k].append(i)
        require(n('main_changed_inputs')<=n('main_input_paths')and
            n('same_compiler_target')<=n('both_main_built') and n('same_compiler_registry')<=n('both_main_built'),
            'invalid build claim')
        if d['manifest_sections']:labels['different_manifest'].append(i)
        if not n('both_main_built'):labels['no_main_build'].append(i)
        if n('both_main_built')and n('changed_unread'):labels['some_changes_not_observed'].append(i)
        if n('both_main_built')and not n('same_compiler_target'):labels['changed_target'].append(i)
        if n('main_delta_outside_src'):labels['other_changed_input'].append(i)
        if d['reference_vcs']=='registered':labels['registered_ref'].append(i)
        if d['reference_vcs']=='marked_dirty':labels['dirty_ref'].append(i)
        if all(n(k)for k in ('both_main_built','same_canonical_lock','same_selected_registry','same_subject_selection',
                        'same_compiler_target','same_compiler_registry'))and not any(n(k)for k in
                        ('changed_unread','main_delta_outside_src','build_rs_changed'))and not d['manifest_sections']and (
                        d['reference_vcs']!='marked_dirty'):
            labels['narrowed'].append(i)
    result=dict(cases=len(rows),receipts=len(rows)*4,by_check=dict(labels),
        file_counts={k:sum(int(x[k])for x in rows)for k in ('old_files','reference_files','changes','src_rs','packaging',
                      'tests','markdown','other','main_input_paths','main_changed_inputs','main_delta_outside_src','changed_unread')},
        program_executions=0,verified_maintenance_trees=0,new_admissions=0)
    return {'trees.csv':table(rows),'summary.json':encoded(result)}
if __name__=='__main__':
    a=flags()
    if a.private:
        refs=gate.production()[3]
        rows=[inspect(i,set(refs[i]['fix_commits']))for i in FOCUS]
    else:rows=view(59,'trees.csv')
    save(59,render(rows),a.create)
    result=view(59,'summary.json')
    print(result['file_counts'],{k:len(ls)for k,ls in result['by_check'].items()})
