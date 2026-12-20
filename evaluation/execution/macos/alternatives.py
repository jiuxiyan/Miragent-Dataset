"""Re-evaluate all candidate locks in a nine-case set. No choice of winning historical root."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path,PurePosixPath

from catalog import HERE,EV,EX,STORE,compare,encoded,endpoints,fingerprint,load,probe,require,sha,table
from history_links import inspect_project
from provenance import blob
from projects import tomllib,REGISTRY as SOURCE
import locked as dep
import original_checks as normal

BASE=HERE/'batches/P5.36'
CASES=['A-100','A-084','A-061','A-032','A-112','A-003','A-048','A-079','A-089']


def examine(online):
    tasks=endpoints()
    items=[]
    union=dep.keyed(dep.registry_module.UNION,'sha256')
    for i in CASES:
        ix=load(STORE/'cases'/i/'index.json')
        t=tasks[i]
        names={(m['artifact_id'],m['member']):m['sha256'] for m in ix['members']}
        groups={}
        for (a,n),h in sorted(names.items()):
            if PurePosixPath(n).name!='Cargo.toml':continue
            d=PurePosixPath(n).parent
            k=names.get((a,str(d/'Cargo.lock')))
            if not k:continue
            m=inspect_project(t,blob(h),blob(k),str(d))
            if m['layout']!='direct' or m['lock_state']!='linked' or m['binding'] not in ('old','reference'):continue
            require(m['dependency_source']=='path','unknown dependency')
            key=(h,k)
            side=m['binding']
            if key in groups:
                require(groups[key]['side']==side,'ambiguous classification')
                groups[key]['occurrences']+=1
                continue
            lock=blob(k)
            pins=set()
            for p in tomllib.loads(lock.decode())['package']:
                if not p.get('source'):continue
                digest=p['checksum']
                obj=dep.REGISTRY.setdefault(digest,dict(crate=p['name'],version=p['version'],sha256=digest,origin='missing'))
                require(p['source']==SOURCE and (obj['crate'],obj['version'])==(p['name'],p['version']),'unknown pin')
                pins.add(digest)
            v=fingerprint([i,side,h,k,'declared-pair'])
            base=dict(a_id=i,lock_sha256=k,locked_version=t['version' if side=='old' else 'reference_endpoint'],
                      result='archived_manifest_and_lock')
            row=dict(a_id=i,binding=side,layout='direct',view_sha256=v)
            status=any(q['manifest_sha256']==h and q['lock_sha256']==k and q['binding']==side for q in ix['projects'])
            item=dict(view=v,i=i,side=side,v=row,baseline=base,name=t['crate'],raw=blob(h),lock=lock,pins=pins,
                      subject=dep.dep.p4.releases(t)[side],holes=pins&set(union),registered=status,occurrences=1)
            item['body']=dep.relocate(item)
            if tomllib.loads(item['body'].decode())['package'].get('autobins') is False:
                item['body']+=b'\n[[bin]]\nname="control_public"\npath="src/bin/control_public.rs"\n[[bin]]\nname="control_private"\npath="src/bin/control_private.rs"\n'
            groups[key]=item
        require(any(not x['registered'] and x['side']=='reference' for x in groups.values()) and
                any(x['registered'] and x['side']=='old' for x in groups.values()),'candidate and original needed')
        items.extend(groups.values())
    extra=dep.registry_module.supplements(union)
    material,_=dep.dep.archive_catalog(dep.REGISTRY,Path.home()/'.cargo/registry/cache'/dep.registry_index().name,STORE)
    projects=[]
    for item in items:
        require(not any(b'feature' in b for b in normal.collect(item['i']).values()),'client adaptation not captured')
        proof,meta,active=dep.examine(item,extra,material,online)
        for h in meta:
            if h not in material:material[h]=dep.get(h,material,False)
        projects.append(dict(**proof,occurrences=item['occurrences'],registered=item['registered'],
                             actual_client_manifest=sha(item['body']),prior_process_verified=False))
        print(item['i'],item['side'],item['registered'],len(active),flush=True)
    return items,extra,material,projects


def review(items):
    output=[]
    for item in items:
        a,b=[normal.inspect(item,t) for t in ('comparison36a','comparison36b')]
        require(all((x['client_sha256'],x['compile'],x['miri'],x['stdout_sha256'])==
                    (y['client_sha256'],y['compile'],y['miri'],y['stdout_sha256']) for x,y in zip(a,b)),
                'repeat differs')
        output.extend(a+b)
    return output


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ['online','create','receipts']:cli.add_argument('--'+key,action='store_true')
    cli.add_argument('--run',choices=['a','b'])
    args=cli.parse_args()
    require(probe()==load(HERE/'environment.json'),'environment drift')
    items,extra,material,projects=examine(args.online)
    compare({BASE/'alternatives.csv':table(projects)},args.create and not args.receipts)
    if args.run:
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda x:normal.run(x,extra,material,'comparison36'+args.run),items))
    if args.receipts:
        records=review(items)
        compare({BASE/'alternative-records.csv':table(records)},args.create)
        print(Counter((r['compile'],r['miri']) for r in records))
