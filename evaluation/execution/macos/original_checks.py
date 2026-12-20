"""Offline controls on archived direct manifests and exact locks. No original entry point is copied."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import tempfile

from catalog import (EX,HERE,HOST,PRIVATE,STORE,archives,compare,encoded,endpoints,
                     fingerprint,keyed,load,probe,require,sha,table)
from projects import environment,extract
from normal import ROLES,collect,isolated
from observations import phase_result
from locked import registry_index,REGISTRY,dep,filename,get,overlay,registry_module,relocate

ROOT=PRIVATE/'direct'
RECOVERED=['A-032','A-066','A-067','A-091','A-094']
SCOPES={'P5.32':RECOVERED,
        'P5.35':['A-013','A-047','A-054','A-116','A-049','A-099','A-114','A-006'],
        'P5.36':['A-060']}


def prepare(ids):
    data,_=dep.archive_catalog(REGISTRY,Path.home()/'.cargo/registry/cache'/registry_index().name,STORE)
    extra=registry_module.supplements(keyed(registry_module.UNION,'sha256'))
    views=keyed(EX.parent/'data/recovered/project-views.csv','view_sha256')
    selected=[]
    for i in ids:
        task=endpoints()[i]
        for v in load(STORE/'cases'/i/'index.json')['projects']:
            side=v['binding']
            if side not in ('old','reference') or v['layout']!='direct':continue
            tag=v['view_sha256']
            require(all(v[k]==views[tag][k] for k in ['a_id','binding','lock_sha256','manifest_sha256']),'view drift')
            lock=dep.p4.blob(STORE,v['lock_sha256'])
            pkgs=dep.p4.toml(lock)['package']
            version=task['version' if side=='old' else 'reference_endpoint']
            require(sum(not p.get('source') and (p['name'],p['version'])==(task['crate'],version)
                        for p in pkgs)==1,'wrong subject')
            item=dict(i=i,side=side,view=tag,lock=lock,raw=dep.p4.blob(STORE,v['manifest_sha256']),
                      name=task['crate'],subject=dep.p4.releases(task)[side],pins=set())
            for p in pkgs:
                if not p.get('source'):continue
                h=p['checksum']
                require(p['source']==dep.p4.REGISTRY and re.fullmatch('[a-f0-9]{64}',h),'unknown dependency')
                if h not in REGISTRY:
                    REGISTRY[h]=dict(crate=p['name'],version=p['version'],sha256=h,origin='additional_lock')
                require((REGISTRY[h]['crate'],REGISTRY[h]['version'])==(p['name'],p['version']),'changed pin')
                item['pins'].add(h)
                if h not in data:
                    try:data[h]=get(h,data,False)
                    except ValueError as e:
                        if not str(e).startswith('missing macOS dependency'):raise
            item['body']=relocate(item)
            selected.append(item)
    require(len(selected)==len({(v['i'],v['side']) for v in selected}) and
            {x['i'] for x in selected}==set(ids),'ambiguous project')
    return selected,extra,data


def anchor(item,turn):
    i,side=item['i'],item['side']
    _,path,digest=next(x for x in archives(endpoints()[i]) if x[0]==side)
    spec=dict(a_id=i,side=side,view=item['view'],run=turn,archive=digest,
              env=load(HERE/'baseline.json')['environment'],lock=sha(item['lock']),
              source_manifest=sha(item['raw']),relocated=sha(item['body']))
    return path,spec


def run(item,extra,material,turn):
    path,base=anchor(item,turn)
    clients=collect(item['i'])
    dest=ROOT/turn/item['view']
    if (dest/'result.json').exists():return
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        root=Path(d).resolve()
        tree=extract(path,base['archive'],root/'subject')
        require((root/'subject/Cargo.toml').read_bytes()==item['subject'],'wrong package manifest')
        local_tree=None
        if 'replacement' in item:
            name,local_hash=item['replacement']
            require(name=='once_cell-1.21.3.crate' and item['i']=='A-085','unknown replacement')
            local=root/name
            local.write_bytes(dep.p4.blob(STORE,local_hash))
            local_tree=extract(local,local_hash,root/'patch/subject')
        overlay(item,root/'cargo',extra,material)
        case=root/'client'
        (case/'src/bin').mkdir(parents=True)
        paths={case/'Cargo.toml':item['body'],case/'Cargo.lock':item['lock']}
        targets={k:case/'src/bin'/('control_'+k+'.rs') for k in ROLES}
        for k in ROLES:paths[targets[k]]=clients[k]
        for p,b in paths.items():p.write_bytes(b)
        def command(cmd,name):
            ret=isolated(root,cmd+['--offline','--locked'],environment(root),360)
            row=dict(code=ret.returncode,status='ok' if not ret.returncode else 'nonzero')
            for k in ('stdout','stderr'):
                b=getattr(ret,k)
                (dest/(name+'.'+k)).write_bytes(b)
                row[k+'_sha256']=sha(b)
            return row
        metadata=command(['metadata','--format-version','1','--filter-platform',HOST],'metadata')
        require(metadata['code']==0,'original metadata failed '+item['i'])
        graph=json.loads((dest/'metadata.stdout').read_bytes())
        pkgs=keyed(graph['packages'],'id')
        client=pkgs[graph['resolve']['root']]
        require(Path(client['manifest_path'])==case/'Cargo.toml' and
                {Path(t['src_path']) for t in client['targets'] if t['name'] in ('control_public','control_private')}
                ==set(targets.values()),'wrong client')
        require(sum(Path(p['manifest_path'])==root/'subject/Cargo.toml' for p in pkgs.values())==1,'subject drift')
        record=dict(**base,metadata=metadata,results={},tree=fingerprint(tree))
        if local_tree:
            require(sum(Path(p['manifest_path'])==root/'patch/subject/Cargo.toml' and p['source'] is None
                        and (p['name'],p['version'])==('once_cell','1.21.3') for p in pkgs.values())==1,
                    'replacement not selected')
            record['replacement_tree']=fingerprint(local_tree)
        for k in ROLES:
            (dest/(k+'.rs')).write_bytes(clients[k])
            args=['--quiet','--bin','control_'+k]
            row=dict(client=sha(clients[k]),check=command(['check',*args],k+'-check'))
            if row['check']['code']==0:row['miri']=command(['miri','run',*args],k+'-miri')
            record['results'][k]=row
        require(all(p.read_bytes()==b for p,b in paths.items()) and all(
                sha((root/'subject'/rel).read_bytes())==h for rel,h in tree.items()),'changed inputs')
        if local_tree:
            from readset import read_inputs
            info,=(case/'target/debug/deps').glob('once_cell-*.d')
            used,generated=read_inputs(case,root/'patch/subject',[info],local_tree,'lib'+info.stem+'.rmeta')
            require('src/lib.rs' in used and not generated and
                    all(sha((root/'patch/subject'/n).read_bytes())==h for n,h in local_tree.items()),
                    'replacement read check')
            record['replacement_inputs']=used
            (dest/'replacement.d').write_bytes(info.read_bytes())
            record['replacement_receipt']=sha(info.read_bytes())
        (dest/'result.json').write_bytes(encoded(record))
        print(turn,item['i'],item['side'],[(v['check']['code'],v.get('miri',{}).get('code')) for v in
                                            record['results'].values()],flush=True)


def inspect(item,turn):
    _,base=anchor(item,turn)
    clients=collect(item['i'])
    dest=ROOT/turn/item['view']
    record=load(dest/'result.json')
    require(all(record[k]==v for k,v in base.items()) and dest.resolve()==dest,'wrong scope')
    require(phase_result(dest,record['metadata'],'metadata')=='pass','lost metadata')
    require(record['tree']==load(PRIVATE/'projects'/item['i']/item['side']/'result.json')['tree'],'source drift')
    observations=[]
    for k in ROLES:
        a=record['results'][k]
        require(a['client']==sha(clients[k])==sha((dest/(k+'.rs')).read_bytes()),'new control')
        c=phase_result(dest,a['check'],k+'-check')
        m=phase_result(dest,a.get('miri'),k+'-miri')
        require((c=='pass')==(m!='not_run'),'phase error')
        observations.append(dict(**base,role=k,client_sha256=a['client'],compile=c,miri=m,
                             stdout_sha256=a.get('miri',{}).get('stdout_sha256',''),receipt=fingerprint(record)))
    return observations


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--phase',choices=SCOPES,default='P5.32')
    cli.add_argument('--run',choices=('a','b'))
    cli.add_argument('--create',action='store_true')
    opt=cli.parse_args()
    require(probe()==load(HERE/'environment.json'),'different environment')
    items,extra,data=prepare(SCOPES[opt.phase])
    if opt.run:
        with ThreadPoolExecutor(3) as pool:list(pool.map(lambda x:run(x,extra,data,opt.run),items))
    else:
        results=[r for it in items for turn in ('a','b') for r in inspect(it,turn)]
        compare({HERE/'batches'/opt.phase/'original.csv':table(results)},opt.create)
        print('observations',len(results),'pass',sum(r['miri']=='pass' for r in results))
