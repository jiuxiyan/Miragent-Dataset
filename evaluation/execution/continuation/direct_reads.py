"""Recheck original lock inputs for the benign client pair only.
The cases are fixed. No historical entry point is accepted or put into a build.
"""
from core import *
import argparse, json, shlex, tempfile
from catalog import probe,archives
from itertools import product

BASE=CONTROL/'direct-inputs'
CHOICE=('A-094','A-091','A-066')
OLD_ROWS=load(MAC/'batches/P5.32/original.csv')
TURNS=('one','two')

def receipt(i,side):
    rows=[r for r in OLD_ROWS if r['a_id']==i and r['side']==side]
    require(len(rows)==4 and {(r['run'],r['role']) for r in rows}==set(product('ab',['public','private']))
        and all(r['compile']==r['miri']=='pass' for r in rows),'earlier control missing')
    keys=['a_id','side','view','archive','env','lock','source_manifest','relocated']
    fixed={k:rows[0][k] for k in keys}
    require(all(all(r[k]==fixed[k] for k in keys) for r in rows),'different source versions')
    clients={r['role']:r['client_sha256'] for r in rows}
    require(len(set(clients.values()))==2 and all(clients[r['role']]==r['client_sha256']for r in rows),'inconsistent clients')
    return dict(**fixed,clients=clients)

def metadata(data):
    items=list(map(json.loads,data.splitlines()))
    require(items[-1]['reason']=='build-finished' and items[-1]['success'] is True,'incomplete build')
    artifacts=[a for a in items if a['reason']=='compiler-artifact']
    require(not any(a['fresh'] for a in artifacts),'previous build reused')
    paths=set()
    for a in artifacts:
        p=Path(a['manifest_path'])
        if p.parent.name=='subject' and 'custom-build' not in a['target']['kind']:paths.add(p.parent)
    require(len(paths)==1,'ambiguous build root')
    subject=paths.pop()
    require({v['target']['name'] for v in artifacts if 'bin' in v['target']['kind'] and
                 Path(v['manifest_path']).parent==subject.parent/'client'}=={'control_private','control_public'},
                 'unexpected client target')
    targets={Path(f) for x in artifacts if Path(x['manifest_path']).parent==subject for f in x['filenames'] if f.endswith('.rmeta')}
    require(len(targets)==1,'unexpected dependency outputs')
    target=targets.pop()
    require(subject.parent/'client'/'target' in target.parents,'unexpected compile target')
    registry=sorted({a['package_id'] for a in artifacts if a['package_id'].startswith('registry+')})
    return subject,target,registry

def inputs(info,subject,target,tree):
    base=subject.parent/'client'
    files={}
    extra=set()
    for line in info.decode().splitlines():
        out,_,body=line.partition(': ')
        if Path(out)!=target:continue
        for token in shlex.split(body):
            path=base/token
            require('..' not in path.parts,'bad dependency relative path')
            if subject in path.parents:
                name=path.relative_to(subject).as_posix()
                require(name in tree,'missing subject file')
                files[name]=tree[name]
            else:
                require(base/'target' in path.parents,'unexpected non-subject file')
                extra.add(str(path.relative_to(base/'target')))
    require(files,'missing subject inputs')
    return files,extra

def run(item,extra,cache,turn,base):
    import original_checks as direct
    from projects import environment,extract
    from normal import isolated,collect
    i,s=item['i'],item['side']
    require(i in CHOICE and s in ('old','reference') and turn in TURNS,'unsupported case')
    path,current=direct.anchor(item,turn)
    current.pop('run')
    clients=collect(i)
    ref=receipt(i,s)
    require({**current,'clients':{k:sha(b)for k,b in clients.items()}}==ref,'changed baseline')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d).resolve()
        subject=root/'subject'
        tree=extract(path,ref['archive'],subject)
        require((subject/'Cargo.toml').read_bytes()==item['subject'],'wrong subject')
        direct.overlay(item,root/'cargo',extra,cache)
        client=root/'client'
        (client/'src/bin').mkdir(parents=True)
        sources={'Cargo.toml':item['body'],'Cargo.lock':item['lock']}
        for k in ['public','private']:sources['src/bin/control_'+k+'.rs']=clients[k]
        for name,b in sources.items():(client/name).write_bytes(b)
        res=isolated(root,['check','--locked','--offline','--message-format=json','--bin','control_public',
                         '--bin','control_private'],environment(root),360)
        require(res.returncode==0,'control compile failed '+i+' '+s)
        sub,target,registry=metadata(res.stdout)
        require(sub==subject and target.is_file(),'actual project changed')
        depfile=target.with_name(target.stem.removeprefix('lib')+'.d')
        raw=depfile.read_bytes()
        files,other=inputs(raw,subject,target,tree)
        require(all((client/n).read_bytes()==b for n,b in sources.items()) and
            all(sha((subject/n).read_bytes())==h for n,h in tree.items()),'modified sources')
        extras={n:sha((client/'target'/n).read_bytes()) for n in sorted(other)}
        outputs={'events.jsonl':res.stdout,'stderr.txt':res.stderr,'dep-info.txt':raw}
        record=dict(ref=ref,turn=turn,tree=fingerprint(tree),files=files,generated=extras,registry=registry,
                    evidence={k:sha(b) for k,b in outputs.items()},command='cargo-check-only')
        dest=base/i/s/turn
        compare({dest/k:b for k,b in {**outputs,'receipt.json':encoded(record)}.items()},True)
        print(i,s,turn,'inputs',len(files),'additional',len(extras),'registry',len(registry),flush=True)

def launch():
    import original_checks as direct
    require(probe()==load(MAC/'environment.json'),'wrong platform')
    items,extra,cache=direct.prepare(CHOICE)
    require(len(items)==6,'missing endpoint project')
    for turn in TURNS:
        for it in items:
            if not (BASE/it['i']/it['side']/turn/'receipt.json').exists():run(it,extra,cache,turn,BASE)

def read():
    import tarfile
    rows=[]
    for i in CHOICE:
        for side,p,h in archives(TASKS[i]):
            require(sha(p.read_bytes())==h,'archive drift')
            with tarfile.open(p,'r:gz') as z:
                tree={f.name.split('/',1)[1]:sha(z.extractfile(f).read()) for f in z if f.isfile()}
            part=[]
            for turn in TURNS:
                d=BASE/i/side/turn
                rec=load(d/'receipt.json')
                require(rec['ref']==receipt(i,side) and rec['turn']==turn and rec['tree']==fingerprint(tree)
                        and rec['command']=='cargo-check-only' and rec['ref']['archive']==h,'changed project or client')
                require(set(rec['evidence'])=={'dep-info.txt','events.jsonl','stderr.txt'} and
                       all((d/k).resolve()==d/k and sha((d/k).read_bytes())==v for k,v in rec['evidence'].items()),'changed evidence')
                root,target,registry=metadata((d/'events.jsonl').read_bytes())
                files,extra=inputs((d/'dep-info.txt').read_bytes(),root,target,tree)
                require(files==rec['files'] and extra==set(rec['generated']) and registry==rec['registry'],'compiler evidence mismatch')
                part.append(rec)
            a,b=part
            require(a['files']==b['files'] and a['registry']==b['registry'] and a['evidence']!=b['evidence'],
                    'builds are not independent and comparable')
            rows.append(dict(a_id=i,side=side,turns=len(part),source_files=len(a['files']),
                generated_files=len(a['generated']),generated_same=sorted(a['generated'].values())==sorted(b['generated'].values()),
                registry_packages=len(a['registry']),read_set=fingerprint(a['files']),registry_set=fingerprint(a['registry']),
                original_lock=a['ref']['lock'],rounds_sha256=fingerprint(part),mode='normal_compile_only'))
    return rows

def render(rows):
    require(len(rows)==6 and {(r['a_id'],r['side'])for r in rows}==set(product(CHOICE,['old','reference'])) and
        all(r['original_lock']==receipt(r['a_id'],r['side'])['lock'] and r['mode']=='normal_compile_only' and
        int(r['turns'])==2 and int(r['source_files'])>0 for r in rows),'invalid offline checks')
    return {'direct-inputs.csv':table(rows)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--collect',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(a.private or not(a.create or a.collect),'need controlled inputs')
    if a.collect:launch()
    rows=read() if a.private else load(OUT/'P5.43/direct-inputs.csv')
    output(43,render(rows),a.create)
    print('verified',len(rows),'endpoint read sets')
