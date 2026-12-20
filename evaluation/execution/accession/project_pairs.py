"""Compare direct lock-backed historical projects without reading or running any entry as a program."""
from register import *
from project_map import tomllib,inspect_project
from project_audit import _resolution
from pathlib import PurePosixPath as Pure
from itertools import product
from copy import deepcopy
FIRST=cohort(51)+cohort(53)
VIEWS=load(MAC/'provenance/views.csv')

def schema(i,manifest,lock,side,ignore_root_name=False):
    doc=tomllib.loads(manifest.decode('utf-8-sig'))
    packages=tomllib.loads(lock.decode('utf-8-sig'))['package']
    name=TASKS[i]['crate']
    typ,subject=_resolution(lock,doc['package'],name,False)
    version=TASKS[i]['version'if side=='old'else 'reference_endpoint']
    require(typ=='linked'and subject['version']==version,'source pin mismatch')
    owner,=[v for v in packages if not v.get('source')and v['name']==doc['package']['name']and
             v['version']==doc['package']['version']]
    keys=('name','version','source','checksum')
    elsewhere=sorted([p.get(k,'')for k in keys]for p in packages if p!=subject and p!=owner)
    require(len(elsewhere)+2==len(packages),'incomplete lock set')
    copy=deepcopy(doc)
    declarations=[]
    for block_id,block in [('',copy),*copy.get('target',{}).items()]:
        for section in ['dependencies','dev-dependencies','dev_dependencies']:
            for alias,raw in list(block.get(section,{}).items()):
                spec={'version':raw}if type(raw)==str else dict(raw)
                if spec.get('package',alias)!=name:continue
                default=spec.get('default-features',spec.get('default_features',True))
                declared=(block_id,section,alias,sorted(spec.get('features',[])),default)
                declarations.append(declared)
                for key in ('path','version'):
                    if key in spec:spec[key]='<endpoint>'
                block[section][alias]=spec
    require(len(declarations)==1,'ambiguous dependency edge')
    if ignore_root_name:copy['package']['name']='<root-package>'
    return fingerprint(copy),fingerprint(elsewhere),fingerprint(declarations)

def entries(i):
    ix=original(i)
    files={}
    for t in ix['members']:
        key=(t['artifact_id'],t['member'])
        require(files.setdefault(key,t['sha256'])==t['sha256'],'ambiguous input')
    roots=defaultdict(set)
    for t in ix['members']:
        if 'harness_entry'not in t['roles']:continue
        p=Pure(t['member']);a=t['artifact_id']
        for parent in p.parents:
            if (a,str(parent/'Cargo.toml')) in files:
                roots[a,parent].add((str(p.relative_to(parent)),t['sha256']))
                break
    found={}
    for (a,parent),values in roots.items():
        m=files[a,str(parent/'Cargo.toml')]
        k=files.get((a,str(parent/'Cargo.lock')))
        meta=inspect_project(TASKS[i],blob(m),blob(k)if k else None,str(parent))
        id_=sha(json.dumps([m,k,sorted(values),meta],sort_keys=True).encode())
        nonempty=frozenset((n,h)for n,h in values if h!=EMPTY)
        require(found.setdefault(id_,nonempty)==nonempty,'tree disagreement')
    require(set(found)=={p['view_sha256']for p in ix['projects']},'unmatched project')
    return found

def pairings(i):
    ents=entries(i)
    return {p['view_sha256']:(p['binding'],ents[p['view_sha256']],
          schema(i,blob(p['manifest_sha256']),blob(p['lock_sha256']),p['binding']))
          for p in original(i)['projects']if p['binding'] in {'old','reference'}and
          p['layout']=='direct'and p['lock_state']=='linked'}
def compare_pairs(i,views):
    grouped=defaultdict(list)
    for h,(s,en,keys)in views.items():grouped[s].append(h)
    result=[]
    for a,b in product(sorted(grouped['old']),sorted(grouped['reference'])):
        _,left,x=views[a];_,right,y=views[b]
        same_path=len({n for n,h in left}&{n for n,h in right})
        common=len(left&right)
        result.append(dict(a_id=i,old=a,reference=b,common_names=same_path,common_files=common,
            same_nonempty_entry_set=bool(left and left==right),same_declarations=x[2]==y[2],
            same_manifest_except_direct_locator=x[0]==y[0],same_other_packages=x[1]==y[1],
            all_declared_checks_match=bool(left and left==right and x==y),execution_confirmed=False))
    return result

def tally(ids,rows):
    groups=defaultdict(list)
    for r in rows:
        require(r['a_id']in ids and int(r['common_names'])>=int(r['common_files'])>=0 and
             str(r['execution_confirmed'])=='False','incorrect comparison')
        groups[r['a_id']].append(r)
    counts=[]
    for i in ids:
        xs=groups[i]
        checked={(r['old'],r['reference'])for r in xs}
        required={s:{v['view'] for v in VIEWS if i==v['a_id'] and v['recorded']==s and v['layout']=='direct'
                  and v['locked_side']==s and v['root_match']=='unique'} for s in ('old','reference')}
        require(checked==set(product(required['old'],required['reference'])) and len(checked)==len(xs),'pair universe '+i)
        true=lambda x:str(x)=='True'
        for r in xs:
            require(true(r['all_declared_checks_match'])==all(true(r[k])for k in
                ('same_nonempty_entry_set','same_declarations','same_manifest_except_direct_locator','same_other_packages'))
                and(not true(r['same_nonempty_entry_set']) or int(r['common_files'])>0),'unsupported equivalence')
        counts.append(dict(a_id=i,old=len(required['old']),reference=len(required['reference']),pairs=len(xs),
            shared_path=sum(int(r['common_names'])>0 for r in xs),shared_file=sum(int(r['common_files'])>0 for r in xs),
            full_entries=sum(true(r['same_nonempty_entry_set']) for r in xs),
            declarations=sum(true(r['same_declarations'])for r in xs),
            same_other_packages=sum(true(r['same_other_packages'])for r in xs),
            comparable_pairs=sum(true(r['all_declared_checks_match'])for r in xs),
            actual_execution=False))
    return counts

def render(rows):
    counts=tally(FIRST,rows)
    result=dict(cases=len(counts),pairs=len(rows),with_paired_direct_projects=sum(r['pairs']>0 for r in counts),
        cases_with_matching_declarations_and_files=sum(r['comparable_pairs']>0 for r in counts),
        comparable_pairs=sum(r['comparable_pairs']for r in counts),actual_execution=0,formal_credit=0)
    return {'projects.csv':table(counts),'cross-check.csv':table(rows),'projects.json':encoded(result)}

if __name__=='__main__':
    opt=flags()
    rows=[r for i in FIRST for r in compare_pairs(i,pairings(i))]if opt.private else view(53,'cross-check.csv')
    save(53,render(rows),opt.create)
    print(view(53,'projects.json'))
