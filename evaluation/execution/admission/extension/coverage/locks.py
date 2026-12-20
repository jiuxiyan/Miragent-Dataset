"""Offline manifest and exact-lock reuse. Only projected Cargo metadata is queried."""
import importlib.util
import subprocess
import tempfile
import io
import json
import argparse
from collections import Counter
from pathlib import Path
from checks import NEXT,P,BASE,E,need,csv_data,table,sha,encoded

def module(n,p):
    spec=importlib.util.spec_from_file_location(n,p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def locked(pkg,name):
    deps=[x for x in pkg.get('dependencies',[]) if x.split()[0]==name]
    need(len(deps)<=1,'ambiguous registry dependency')
    return bool(deps)


def graph(data):
    """Only preserve package/version topology, never local manifest locations."""
    names={p['id']:(p['name'],p['version']) if p['source'] else
           (('subject',p['version']) if p['name']=='rand' else ('client','')) for p in data['packages']}
    nodes={names[n['id']][0]:n for n in data['resolve']['nodes']}
    need(names[data['resolve']['root']][0]=='client' and 'subject' in nodes and
         len(nodes)==len(names),'unexpected scope')
    edges=sorted((names[n['id']],names[x]) for n in nodes.values() for x in n['dependencies'])
    return {name:any(names[d][0]=='log' for d in nodes[name]['dependencies']) for name in ('subject','client')},sha(encoded(edges))


class MetadataOnly:
    def __init__(self):self.cargo=[]
    def run(self,cmd,**kwargs):
        need(cmd[1] in ('metadata','tree') and '--offline' in cmd and '--locked' in cmd,'command scope')
        out=subprocess.run(cmd,**kwargs)
        if cmd[1]=='metadata' and out.returncode==0:self.cargo.append(graph(json.loads(out.stdout)))
        return out


def recompute():
    dep=module('review_manifest',NEXT/'remaining/dependencies/audit.py')
    comp=module('review_compile_lock',NEXT/'priority/compile/audit.py')
    p4=dep.p4
    cargo=Path.home()/'.cargo'
    tools=(Path.home()/'.rustup/toolchains/nightly-aarch64-apple-darwin/bin').resolve()
    indexes=list((cargo/'registry/index').glob('index.crates.io-*'))
    need(len(indexes)==1,'ambiguous registry')
    idx=indexes[0]
    cache=cargo/'registry/cache'/idx.name
    reg={r['sha256']:r for r in csv_data(dep.BASE/'dependencies.csv')}
    items=dep.blocked_views(BASE,reg)
    archives,_=dep.archive_catalog(reg,cache,BASE)
    projects,pins=comp.collect(cargo,BASE)
    for n,t in [('projects.csv',projects),('dependencies.csv',pins)]:
        need(comp.csv_bytes(t)==(NEXT/'priority/compile'/n).read_bytes(),'compile inputs changed')
    endpoints={c['a_id']:c for c in csv_data(E/'data/endpoints.csv')}
    direct=[]
    macro=[]
    meta=MetadataOnly()
    dep.subprocess=meta
    keys={'A-059':'parking_lot','A-067':'log','A-078':'pin-utils','A-082':'parking_lot','A-094':'pin-utils'}
    for i,name in keys.items():
        ep=endpoints[i]
        for side,mf in sorted(p4.releases(ep).items()):
            ver=ep['version' if side=='old' else 'reference_endpoint']
            manifest=p4.toml(mf)
            declaration=manifest.get('dependencies',{}).get(name)
            features=manifest.get('features',{})
            selector="required"
            if declaration is None:
                selector='feature_empty'
            elif declaration.get('optional'):
                if name in features.get('std',[]):selector='activated_by_std'
                elif ('dep:'+name) in features.get(name,[]):selector='activated_by_log'
                else:raise ValueError('unknown feature provenance')
            requirement=declaration['version'] if declaration else ''
            if i in ('A-078','A-082'):
                vv=[x for x in projects if x['a_id']==i and x['side']==side]
                need(len(vv)==3 and all(r['features']=='std' and r['default_features']=='false' for r in vv),'unexpected properties')
                links=[x for x in pins if x['a_id']==i and x['crate']==name and x[side+'_distance']==1]
                need(len(links)==1 and links[0][side+'_direct_requirement']==requirement,'compile distance')
                key=links[0]
                lock_hashes=[r['lock_sha256'] for r in vv]
                actual='not_run'
                bound='archived'
            else:
                match=[x for x in items if x['v']['a_id']==i and x['v']['locked_version']==ver]
                need(len(match)==1,'runtime view')
                item=match[0]
                known=[(h,reg[h]) for h in item['pins'] if reg[h]['crate']==name]
                need(len(known)==1,'registry pin missing')
                h,raw=known[0]
                key=dict(raw,sha256=h)
                lock_hashes=[item['src']['lock_sha256']]
                bound=item['v']['binding']
                need(locked(item['root'],name)==bool(declaration),'direct lock disagreement')
                if i=='A-059':
                    need(item['v']['metadata']=='name_conflict','identity constraint')
                    actual='name_conflict'
                else:
                    prior=len(meta.cargo)
                    proof=dep.inspect_view(item,reg,idx,archives,tools,Path(tempfile.gettempdir()))
                    actual=proof['result']
                    if i=='A-067':
                        need(actual=='filtered_metadata_matched' and len(meta.cargo)==prior+1,'metadata missing')
                        edges,treehash=meta.cargo[-1]
                        need(edges['client'] and edges['subject']==(side=='old') and 'log' in
                             proof['root_target_features'].split('|'),'platform graph changed')
                        macro.append(dict(a_id=i,side=side,version=ver,log_feature='enabled',
                            client_to_log=int(edges['client']),subject_to_log=int(edges['subject']),
                            registry_set=proof['active_pins_digest'],graph_digest=treehash,
                            metadata_only=1))
                    else:
                        need(actual=='locked_version_absent','blocked dependency state changed')
            canonical={k:key[k] for k in ('crate','version','sha256')}
            entry,status=dep.read_sparse(idx,canonical)
            f=cache/(name+'-'+key['version']+'.crate')
            obj=BASE/'objects'/key['sha256'][:2]/key['sha256']
            available=any(x.is_file() and sha(x.read_bytes())==key['sha256'] for x in (f,obj)) or key['sha256'] in archives
            direct.append(dict(a_id=i,side=side,release_version=ver,manifest_sha256=sha(mf),
                view=bound,locks=len(lock_hashes),lock_set_sha256=sha(encoded(sorted(lock_hashes))),
                dependency=name,requirement=requirement,feature=selector,pin=key['version'],
                archive_sha256=key['sha256'],sparse=status,archive_found=int(available),result=actual))
    return direct,macro


def verify(rows,log):
    keys={(x['a_id'],x['side']) for x in rows}
    need(len(rows)==len(keys)==10,'incorrect coverage')
    expect={('A-078',s) for s in ('old','reference')}|{('A-094',s) for s in ('old','reference')}
    affected={('A-082',s) for s in ('old','reference')}|{('A-059','old')}
    for pkg,ver,group,idx in [('pin-utils','0.1.1',expect,'version_absent'),
                              ('parking_lot','0.11.2',affected,'indexed')]:
        target=[x for x in rows if x['dependency']==pkg and x['pin']==ver]
        need({(x['a_id'],x['side']) for x in target}==group and len(set(x['archive_sha256'] for x in target))==1,'scope changed')
        need(all(x['sparse']==idx and int(x['archive_found'])==0 for x in target),'dependency drift')
    need(all(r['feature']=='activated_by_std' for r in rows if r['a_id']=='A-082'),'feature drift')
    need(len(log)==2 and {r['side'] for r in log}=={'old','reference'} and
         len({r['registry_set'] for r in log})==1 and len({r['graph_digest'] for r in log})==2,'active graph')
    need(all(int(r['client_to_log'])==1 and int(r['subject_to_log'])==int(r['side']=='old') for r in log),
         'log edge mismatch')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--full',action='store_true')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    paths=[P/'bindings.csv',P/'logging.csv']
    records=recompute() if args.full or args.create else list(map(csv_data,paths))
    verify(*records)
    for path,rows in zip(paths,records):
        if args.create:
            with path.open('xb') as f:f.write(table(rows))
        need(path.read_bytes()==table(rows),'output changed')
    print('10 release views checked, including 2 contextual A-059 views. No Rust clients executed.')


if __name__=='__main__':
    main()
