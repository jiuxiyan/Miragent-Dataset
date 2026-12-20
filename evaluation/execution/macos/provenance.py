"""Check package and source inventories plus lock membership without interpreting a target program."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import tarfile
from catalog import (EV,EX,HERE,STORE,archives,compare,encoded,endpoints,fingerprint,keyed,load,queue,require,sha,table)
from projects import REGISTRY,tomllib

OLD=keyed(EX/'next/remaining/visibility.csv')
SKIP={'tests','test','examples','benches','fixtures'}
BASE=HERE/'provenance'


def package(t,side,path,h,declared):
    require(sha(path.read_bytes())==h and path.resolve()==path,'release drift')
    tree={}
    src={}
    vcs={}
    with tarfile.open(path,'r:gz') as z:
        for m in z:
            if m.isdir():continue
            root,rel=m.name.split('/',1)
            require(root==path.stem and m.isfile() and not set(rel.split('/'))&{'','.','..'}
                    and '\\' not in rel and rel not in tree,'member mismatch')
            b=z.extractfile(m).read()
            tree[rel]=sha(b)
            if rel=='.cargo_vcs_info.json':vcs=json.loads(b)
            if rel=='Cargo.toml':
                pkg=tomllib.loads(b.decode('utf-8-sig'))['package']
                require(pkg['name']==t['crate'] and pkg['name']+'-'+pkg['version']==root,'release identity')
            if rel.startswith('src/') and rel.endswith('.rs') and not {p.lower() for p in Path(rel).parts}&SKIP:
                src[rel]=sha(b)
    if side=='old':
        require(sha(json.dumps(src,sort_keys=True).encode())==OLD[t['a_id']]['source_list_sha256'],'visible inventory changed')
    vcsid=vcs.get('git',{}).get('sha1','')
    require(not vcsid or re.fullmatch('[a-f0-9]{40}',vcsid),'vcs format')
    state=('missing' if not vcsid else 'dirty' if vcs['git'].get('dirty') else
           'no_declared_commit' if not declared else 'exact' if vcsid in declared else 'not_exact')
    return src,dict(tree=fingerprint(tree),files=len(src),src=fingerprint(src),vcs=state,
                    packaged_lock='Cargo.lock' in tree,manifest=tree['Cargo.toml'])


def blob(h):
    p=STORE/'objects'/h[:2]/h
    require(p.resolve()==p and re.fullmatch('[0-9a-f]{64}',h) and sha(p.read_bytes())==h,'object drift')
    return p.read_bytes()


def view(t,v):
    i=t['a_id']
    doc=tomllib.loads(blob(v['manifest_sha256']).decode('utf-8-sig'))
    dep=doc.get('dependencies',{})
    sel=[d for k,d in dep.items() if isinstance(d,dict) and d.get('package',k)==t['crate']]
    root=doc.get('package',{})
    lock=v['lock_sha256']
    local=[]
    state='no_lock'
    mapping='absent'
    resolution='not_established'
    if lock:
        pkgs=tomllib.loads(blob(lock).decode('utf-8-sig'))['package']
        local=[p for p in pkgs if not p.get('source')]
        subjects=[p for p in (pkgs if v['dependency_source']=='registry' else local) if p['name']==t['crate']]
        match=[p for p in local if p['name']==root.get('name') and p['version']==root.get('version')]
        mapping='unique' if len(match)==1 else 'conflict'
        if len(subjects)==1:
            ver=subjects[0]['version']
            state='old' if ver==t['version'] else 'reference' if ver==t['reference_endpoint'] else 'other'
            if v['dependency_source']=='registry' and state in ('old','reference'):
                ok=subjects[0].get('source')==REGISTRY and subjects[0].get('checksum')==t[
                    'source_sha256' if state=='old' else 'reference_sha256']
                resolution='registry_checksum' if ok else 'source_conflict'
                require(ok or (v['lock_state']=='unchecked' and v['binding']=='ambiguous'),
                        'registry archive mismatch')
            elif state in ('old','reference'):
                resolution='local_version_only'
        else:state='ambiguous' if subjects else 'absent'
    if v['lock_state']=='linked' and v['binding'] in ('old','reference'):
        require(state==v['binding'],'historical version mismatch '+i)
    return dict(a_id=i,view=v['view_sha256'],recorded=v['binding'],layout=v['layout'],dependency_source=v['dependency_source'],manifest=v['manifest_sha256'],
                lock=lock,locked_side=state,source_resolution=resolution,root_match=mapping,direct_subject=len(sel),
                local_packages=len(local),original_entries=v['entry_files'],occurrences=v['occurrences'],
                original_execution_binding='unverified')


def collect():
    tasks=endpoints(private=True)
    described=keyed([json.loads(s) for s in (EV/'data/cases.jsonl').read_text().splitlines()])
    endpoints_new={(r['a_id'],r['side']):r for r in load(HERE/'dependencies/endpoints.csv')}
    rows=[]
    views=[]
    pub=keyed(EV/'data/recovered/project-views.csv','view_sha256')
    for i,r in queue().items():
        t=tasks[i]
        declared=set(described[i]['fix_commits'])
        parts=[]
        rec=dict(a_id=i,batch=r['batch'],version=t['version'],reference=t['reference_endpoint'],
                 registered_commits=len(declared),visibility_priority=OLD[i]['priority'])
        for side,path,h in archives(t):
            src,data=package(t,side,path,h,declared)
            parts.append(src)
            now=endpoints_new[i,side]
            require(now['source_tree']==data['tree'] and now['archive_sha256']==h,'macOS source mismatch')
            rec.update({side+'_'+k:v for k,v in data.items()})
        a,b=parts
        relevant=[]
        for v in load(STORE/'cases'/i/'index.json')['projects']:
            w=pub[v['view_sha256']]
            require(all(w[k]==v[k] for k in ['a_id','binding','layout','lock_state','lock_sha256','manifest_sha256']),
                    'different view')
            relevant.append(view(t,w))
        views+=relevant
        n=Counter(v['recorded'] for v in relevant)
        rec.update(unchanged=sum(a[k]==b[k] for k in set(a)&set(b)),
                   changed=sum(a[k]!=b[k] for k in set(a)&set(b)),old_only=len(set(a)-set(b)),
                   reference_only=len(set(b)-set(a)),original_old=n['old'],original_reference=n['reference'],
                   original_other=len(relevant)-n['old']-n['reference'],
                   matching_lock_old=sum(v['recorded']==v['locked_side']=='old' and v['root_match']=='unique' for v in relevant),
                   matching_lock_reference=sum(v['recorded']==v['locked_side']=='reference' and v['root_match']=='unique' for v in relevant),
                   model_release='withheld')
        rows.append(rec)
    require(set(keyed(views,'view'))==set(pub),'incomplete original view set')
    return rows,views


def report(rows,views):
    require(set(keyed(rows))==set(queue()) and
            set(keyed(views,'view'))==set(keyed(EV/'data/recovered/project-views.csv','view_sha256')),'wrong inventory')
    for r in rows:
        n=Counter(v['recorded'] for v in views if v['a_id']==r['a_id'])
        shared=int(r['unchanged'])+int(r['changed'])
        require(int(r['old_files'])==shared+int(r['old_only']) and
                int(r['reference_files'])==shared+int(r['reference_only']) and
                int(r['original_old'])==n['old'] and int(r['original_reference'])==n['reference'] and
                r['model_release']=='withheld','pair inconsistency')
    info=dict(cases=len(rows),views=len(views),old_files=sum(int(r['old_files']) for r in rows),
              reference_files=sum(int(r['reference_files']) for r in rows),
              old_vcs=Counter(r['old_vcs'] for r in rows),reference_vcs=Counter(r['reference_vcs'] for r in rows),
              original_binding=Counter(r['recorded'] for r in views),
              matching_both_locks=sum(int(r['matching_lock_old'])>0 and
                                      int(r['matching_lock_reference'])>0 for r in rows),
              resolution=Counter(v['source_resolution'] for v in views),root=Counter(v['root_match'] for v in views),released=0)
    print(info)
    return {BASE/'pairs.csv':table(rows),BASE/'views.csv':table(views),BASE/'summary.json':encoded(info)}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    opt=ap.parse_args()
    require(opt.private or not opt.create,'private access necessary')
    inputs=collect() if opt.private else (load(BASE/'pairs.csv'),load(BASE/'views.csv'))
    compare(report(*inputs),opt.create)
