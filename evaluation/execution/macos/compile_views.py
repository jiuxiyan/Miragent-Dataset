"""Check both original compile-project lock sets on macOS. Archive entry points never run."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from importlib.util import module_from_spec,spec_from_file_location
import io
import json
from pathlib import PurePosixPath
from zipfile import ZipFile
from catalog import (EX,EV,HERE,PRIVATE,STORE,compare,encoded,endpoints,fingerprint,keyed,load,
                     probe,require,sha,table)
import locked as deps
import original_checks as normal
from projects import REGISTRY as SOURCE, tomllib

OUT=HERE/'batches/P5.34'
SRC=EX/'p5/compile/audit.py'
require(sha(SRC.read_bytes())=='adf12a5de44d8e989038ebeb300fc6057be6991557c31042c9d945e99d46fd96',
        'archive audit changed')
spec=spec_from_file_location('compile_inventory',SRC)
old=module_from_spec(spec)
spec.loader.exec_module(old)


def read():
    materials=deps.dep.p4.MAT
    idx=old.table(materials/'inventory-and-report/Miragent-Recovery-Archive-Index.csv','artifact_id',
                  '24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a')
    raw=(materials/'materials/Miragent-Recovered-Evaluator-Evidence-part15.zip').read_bytes()
    require(sha(raw)=='dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010','wrong collection')
    tasks=keyed(EV/'data/endpoints.csv')
    items=[]
    union=keyed(deps.registry_module.UNION,'sha256')
    with ZipFile(io.BytesIO(raw)) as outer:
        for i,n in old.ART.items():
            t=tasks[i]
            row=idx['ART-'+n]
            b=outer.read(row['delivery_member'])
            require(sha(b)==row['sha256'],'inner archive')
            with ZipFile(io.BytesIO(b)) as z:
                old.audit_one(i,z,t)
                if i not in ['A-078','A-082']:continue
                manifest,=[p for p in z.namelist() if p.endswith('/harness-manifest.json')]
                doc=json.loads(z.read(manifest))
                require(len(doc['projects'])==6,'wrong project count')
                grouped={}
                for rec in doc['projects']:
                    suffix='/'+('/'.join(PurePosixPath(rec['path']).parts[-2:]))+'/Cargo.toml'
                    base,=[p[:-10] for p in z.namelist() if p.endswith(suffix)]
                    m=z.read(base+'Cargo.toml')
                    lock=z.read(base+'Cargo.lock')
                    side='old' if rec['version']==t['version'] else 'reference'
                    require(rec['version']==t['version' if side=='old' else 'reference_endpoint']
                            and rec['features']==['std'] and not rec['default_features'],'profile mismatch')
                    pkgs=tomllib.loads(lock.decode())['package']
                    pins=set()
                    for p in pkgs:
                        if not p.get('source'):continue
                        h=p['checksum']
                        info=deps.REGISTRY.setdefault(h,dict(crate=p['name'],version=p['version'],sha256=h,origin='missing'))
                        require(p['source']==SOURCE and (info['crate'],info['version'])==(p['name'],p['version']),
                                'unknown registry source')
                        pins.add(h)
                    digest=fingerprint([i,side,sha(m),sha(lock)])
                    require(grouped.setdefault(side,pins)==pins,'arm pin drift')
                    v=dict(a_id=i,view_sha256=digest,binding=side,layout='direct')
                    prior=dict(a_id=i,lock_sha256=sha(lock),locked_version=rec['version'],result='compile_archive')
                    item=dict(v=v,view=digest,baseline=prior,i=i,side=side,name=t['crate'],raw=m,lock=lock,
                              subject=deps.dep.p4.releases(t)[side],pins=pins,holes=pins&set(union))
                    item['body']=deps.relocate(item)
                    items.append(item)
    require(len(items)==len({x['view'] for x in items})==12,'need twelve distinct projects')
    return items,union


def prepare(online):
    items,union=read()
    extra=deps.registry_module.supplements(union)
    material,_=deps.dep.archive_catalog(deps.REGISTRY,deps.Path.home()/'.cargo/registry/cache'/deps.registry_index().name,STORE)
    pin_rows=[]
    proofs=[]
    for item in items:
        proof,meta,active=deps.examine(item,extra,material,online)
        proofs.append(proof)
        for h in sorted(meta):
            r=deps.REGISTRY[h]
            pin_rows.append(dict(view=proof['view'],a_id=item['i'],side=item['side'],crate=r['crate'],version=r['version'],
                                 sha256=h,used='normal_build' if h in active else 'metadata_only',prior_gap=h in union))
            if h not in material:material[h]=deps.get(h,material,False)
        print(item['i'],item['side'],len(meta),len(active),flush=True)
    return items,proofs,pin_rows,extra,material


def validate(proofs,rows,create=False):
    by=keyed(proofs,'view')
    require(len(by)==12 and Counter((x['a_id'],x['side']) for x in proofs)==
            Counter({(i,k):3 for i in ['A-078','A-082'] for k in ['old','reference']}),'missing view')
    active=set()
    prior=set()
    for tag,v in by.items():
        members=[r for r in rows if r['view']==tag]
        chosen={r['sha256'] for r in members if r['used']=='normal_build'}
        require(len(members)==int(v['metadata_registry']) and len(chosen)==int(v['normal_build']) and
                fingerprint(sorted(chosen))==v['active_sha256'],'wrong pin set')
        require(all(v['side']==r['side'] and r['a_id']==v['a_id'] for r in members),'cross-project assignment')
        active.update(chosen)
        prior.update(r['sha256'] for r in members if r['sha256'] in chosen and str(r['prior_gap'])=='True')
    summary=dict(projects=len(proofs),normal_build=len(active),prior_missing_selected=len(prior),
                 metadata=len(set(x['sha256'] for x in rows)))
    compare({OUT/'locks.csv':table(proofs),OUT/'pins.csv':table(rows),OUT/'locks.json':encoded(summary)},create)
    print(summary)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',choices=['a','b'])
    for v in ['create','private','online','receipts']:cli.add_argument('--'+v,action='store_true')
    opt=cli.parse_args()
    if not opt.private:
        require(not any([opt.create,opt.run,opt.online,opt.receipts]),'private inputs needed')
        validate(load(OUT/'locks.csv'),load(OUT/'pins.csv'))
    else:
        require(probe()==load(HERE/'environment.json'),'host mismatch')
        items,proofs,rows,extra,material=prepare(opt.online)
        validate(proofs,rows,opt.create and not opt.receipts)
        selected={}
        for item in items:selected.setdefault((item['i'],item['side']),item)
        if opt.run:
            with ThreadPoolExecutor(2) as pool:
                list(pool.map(lambda x:normal.run(x,extra,material,'M34'+opt.run),selected.values()))
        if opt.receipts:
            data=[r for x in selected.values() for turn in ['a','b'] for r in normal.inspect(x,'M34'+turn)]
            compare({OUT/'original.csv':table(data)},opt.create)
            print(Counter((r['compile'],r['miri']) for r in data))
