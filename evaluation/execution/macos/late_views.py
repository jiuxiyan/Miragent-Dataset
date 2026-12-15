"""Test new benign clients in archived declared environments, retaining tentative reference ownership."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import re
import tarfile
import io
from pathlib import Path,PurePosixPath

from catalog import HERE,PRIVATE,STORE,compare,encoded,endpoints,fingerprint,load,probe,require,sha,table
from history_links import inspect_project
from provenance import blob
import original_checks as checks
from locked import dep,registry_index,CACHE,REGISTRY,relocate
from projects import tomllib

OUT=HERE/'batches/P5.36'
PATCH='42f5e15c9953c5e4ccceeb2e7382a716482c34515315f7b03532b8b4e8393d2d'


def archived():
    items,extra,material=checks.prepare(['A-031','A-060'])
    data,_=dep.archive_catalog(REGISTRY,Path.home()/'.cargo/registry/cache'/registry_index().name,STORE)
    material.update(data)
    for i in ['A-012','A-021','A-035','A-085']:
        task=endpoints()[i]
        ix=load(STORE/'cases'/i/'index.json')
        names={(r['artifact_id'],r['member']):r['sha256'] for r in ix['members']}
        seen=set()
        for (archive,name),h in sorted(names.items()):
            if PurePosixPath(name).name!='Cargo.toml':continue
            root=PurePosixPath(name).parent
            k=names.get((archive,str(root/'Cargo.lock')))
            if not k or (h,k) in seen:continue
            manifest,lock=blob(h),blob(k)
            proof=inspect_project(task,manifest,lock,str(root))
            side=proof['binding']
            if side not in ['old','reference'] or proof['layout']!='direct' or proof['lock_state']!='linked':continue
            seen.add((h,k))
            present=[r['view_sha256'] for r in ix['projects'] if r['manifest_sha256']==h and r['lock_sha256']==k]
            require((side=='old' and len(present)==1) or (side=='reference' and not present),
                    'candidate status has changed')
            key=present[0] if present else fingerprint([i,side,h,k,'tentative'])
            obj=dict(i=i,side=side,view=key,raw=manifest,lock=lock,subject=dep.p4.releases(task)[side],
                     name=task['crate'],pins=set(),candidate=not present)
            require(all(not p.get('source') for p in tomllib.loads(lock.decode())['package']),'unexpected registry')
            if i=='A-085':
                doc=tomllib.loads(manifest.decode())
                origins=doc.pop('patch')
                require(list(origins)==['crates-io'] and list(origins['crates-io'])==['once_cell'] and
                        list(origins['crates-io']['once_cell'])==['path'],'replacement scope')
                pin=dict(crate='once_cell',version='1.21.3',sha256=PATCH)
                require(PATCH in names.values() and sha(blob(PATCH))==PATCH and
                        dep.read_sparse(registry_index(),pin)[0] and dep.read_sparse(CACHE/'registry/index'/registry_index().name,pin)[0],
                        'unverified local override')
                dep_path=doc['dependencies'][task['crate']].pop('path')
                require(dep.p4.clean_manifest(doc) and dep.p4.clean_manifest(tomllib.loads(obj['subject'].decode())),
                        'unknown dependency configuration')
                doc['dependencies'][task['crate']]['path']='../subject'
                other=origins['crates-io']['once_cell']['path']
                origins['crates-io']['once_cell']['path']='../patch/subject'
                doc['patch']=origins
                text=manifest.decode()
                for before,after in [(dep_path,'../subject'),(other,'../patch/subject')]:
                    text,count=re.subn(r'(\bpath\s*=\s*)"'+re.escape(before)+'"',r'\1"'+after+'"',text)
                    require(count==1,'non-unique patch path')
                require(tomllib.loads(text)==doc,'unexpected override')
                obj.update(body=text.encode(),replacement=('once_cell-1.21.3.crate',PATCH))
            else:
                obj['body']=relocate(obj)
            if i=='A-035':
                require(tomllib.loads(obj['body'].decode())['package']['autobins'] is False,'bin scope')
                obj['body']+=b'\n[[bin]]\nname="control_public"\npath="src/bin/control_public.rs"\n[[bin]]\nname="control_private"\npath="src/bin/control_private.rs"\n'
            items.append(obj)
    require(len(items)==len({(a['i'],a['side']) for a in items})==12,'incomplete or ambiguous set')
    return items,extra,material


def validate(items):
    rows=[]
    local=[]
    with tarfile.open(fileobj=io.BytesIO(blob(PATCH))) as z:
        inventory={m.name.split('/',1)[1]:sha(z.extractfile(m).read()) for m in z if m.isfile()}
    for item in items:
        for run in ('late36a','late36b'):
            source='candidate_reference' if item.get('candidate') else 'registered_project'
            for row in checks.inspect(item,run):
                rows.append(dict(row,origin=source,bin_targets_added=item['i']=='A-035',
                                 historical_result_verified=False))
            if item['i']!='A-085':continue
            dest=checks.ROOT/run/item['view']
            rec=load(dest/'result.json')
            read=rec['replacement_inputs']
            require(rec['replacement_tree']==fingerprint(inventory) and 'src/lib.rs' in read and
                    all(inventory[k]==v for k,v in read.items()) and
                    sha((dest/'replacement.d').read_bytes())==rec['replacement_receipt'],'override evidence drift')
            local.append(dict(a_id='A-085',side=item['side'],run=run,archive=PATCH,
                   input_files=len(read),input_sha256=fingerprint(read),raw_record=rec['replacement_receipt']))
    require(len(rows)==48 and len(local)==4 and len({r['input_sha256'] for r in local})==1,'series mismatch')
    return rows,local


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',choices=['a','b'])
    cli.add_argument('--create',action='store_true')
    arg=cli.parse_args()
    require(probe()==load(HERE/'environment.json'),'wrong profile')
    items,extra,material=archived()
    if arg.run:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda x:checks.run(x,extra,material,'late36'+arg.run),items))
    else:
        rows,local=validate(items)
        compare({OUT/'late.csv':table(rows),OUT/'local.csv':table(local)},arg.create)
        print(len(rows),'observations,',sum(r['miri']=='pass' for r in rows),'passed')
