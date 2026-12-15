"""Read rustc dep-info for clean, locked builds with a blank client. No historical entry points."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shlex
import tempfile
from catalog import (HERE,PRIVATE,archives,compare,encoded,endpoints,fingerprint,load,probe,queue,
                     require,sha,table)
from normal import copy_cache,isolated
from projects import WORK,environment,extract

OUT=PRIVATE/'compiler-reads'
BLANK=b'#![forbid(unsafe_code)]\nfn main() {}\n'


def read_inputs(case,subject,paths,tree,artifact):
    files={}
    extra=[]
    for d in paths:
        for raw in d.read_text().splitlines():
            if ': ' not in raw or raw.startswith('#'):continue
            name,body=raw.split(': ',1)
            if not name.endswith('.rmeta') or Path(name).name!=artifact:continue
            for token in shlex.split(body):
                path=(case/token).resolve()
                require(path.is_file() and case.parent in path.parents,'unexpected rustc input')
                if subject in path.parents:
                    rel=path.relative_to(subject).as_posix()
                    require(rel in tree and tree[rel]==sha(path.read_bytes()),'dep-info mismatch')
                    files[rel]=tree[rel]
                else:
                    require(case/'target' in path.parents,'non-local subject input')
                    extra.append(sha(path.read_bytes()))
    return files,sorted(set(extra))


def capture(t,side,path,h,folder):
    i=t['a_id']
    d=OUT/folder/i/side
    if (d/'result.json').is_file():return
    require(d.resolve()==d,'indirect evidence')
    cfg=WORK/i/side
    profile=load(cfg/'result.json')
    graph=load(cfg/'graph.json')
    require(profile['archive']==h and fingerprint(graph)==profile['graph'],'wrong package')
    body=(cfg/'Cargo.toml').read_bytes()
    lock=(cfg/'Cargo.lock').read_bytes()
    require(sha(lock)==profile['locked'],'different lock')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        case=root/'client'
        subject=root/'subject'
        (case/'src').mkdir(parents=True)
        tree=extract(path,h,subject)
        require(fingerprint(tree)==profile['tree'],'wrong delivery')
        copy_cache(root,lock,graph)
        inputs={'Cargo.toml':body,'Cargo.lock':lock,'src/main.rs':BLANK}
        for f,b in inputs.items():(case/f).write_bytes(b)
        cmd=['check','--locked','--offline','--message-format=json']
        res=isolated(root,cmd,environment(root),300)
        d.mkdir(parents=True,exist_ok=True)
        (d/'cargo.jsonl').write_bytes(res.stdout)
        (d/'stderr.txt').write_bytes(res.stderr)
        artifacts=[a for a in map(json.loads,res.stdout.splitlines())
                   if a['reason']=='compiler-artifact' and
                   Path(a['manifest_path'])==subject/'Cargo.toml' and 'custom-build' not in a['target']['kind']]
        files,extra={},[]
        status='compile_failed' if res.returncode else 'no_library_metadata'
        if not res.returncode:
            targets=[p for a in artifacts for p in a['filenames'] if p.endswith('.rmeta')]
            if len(targets)==1:
                target=Path(targets[0])
                name=target.stem[3:] if target.stem.startswith('lib') else target.stem
                depfile=target.with_name(name+'.d')
                require(case/'target' in depfile.parents and depfile.is_file(),'dep-info missing')
                (d/'compiler.d').write_bytes(depfile.read_bytes())
                files,extra=read_inputs(case,subject,[depfile],tree,target.name)
                expected=Path(artifacts[0]['target']['src_path']).relative_to(subject).as_posix()
                require(expected in files,'missing subject input')
                status='source_verified'
        require(all((case/k).read_bytes()==b for k,b in inputs.items()) and
                all(sha((subject/n).read_bytes())==v for n,v in tree.items()),'changed during build')
        record=dict(a_id=i,side=side,tree=profile['tree'],lock=profile['locked'],package=h,
                    env=load(HERE/'baseline.json')['environment'],client=sha(BLANK),
                    compiler_exit=res.returncode,files=files,generated=extra,status=status,
                    evidence={f.name:sha(f.read_bytes()) for f in d.iterdir() if f.is_file()})
        (d/'result.json').write_bytes(encoded(record))


def launch(i,t,run):
    for side,p,h in archives(t):
        try:
            capture(t,side,p,h,run)
            data=load(OUT/run/i/side/'result.json')
            print(i,side,data['status'],len(data['files']),flush=True)
        except Exception as e:
            print(i,side,'incomplete',type(e).__name__,str(e)[:115],flush=True)


def review(i,t,series):
    rows=[]
    for side,p,h in archives(t):
        cfg=load(WORK/i/side/'result.json')
        records=[]
        for attempt in series:
            d=OUT/attempt/i/side
            rec=load(d/'result.json')
            require(d.resolve()==d and rec['env']==load(HERE/'baseline.json')['environment'] and
                    rec['a_id']==i and rec['side']==side and rec['lock']==cfg['locked'] and rec['tree']==cfg['tree']
                    and rec['package']==h and rec['client']==sha(BLANK),'input drift')
            require(all(Path(f).name==f and (d/f).resolve()==d/f and sha((d/f).read_bytes())==v
                        for f,v in rec['evidence'].items()),'raw compiler receipt changed')
            require((rec['compiler_exit']!=0)==(rec['status']=='compile_failed') and
                    bool(rec['files'])==(rec['status']=='source_verified'),'wrong compiler outcome')
            records.append(rec)
        a,b=records
        require((a['status'],a['compiler_exit'],a['files'])==(b['status'],b['compiler_exit'],b['files']),
                'different declared inputs '+i)
        rows.append(dict(a_id=i,side=side,archive=h,tree=cfg['tree'],lock=cfg['locked'],runs=2,
                         status=a['status'],reported_files=len(a['files']),source_sha256=fingerprint(a['files']),
                         generated=len(a['generated']),generated_stable=a['generated']==b['generated'],
                         receipt_a=fingerprint(a),receipt_b=fingerprint(b)))
    return rows


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--run',choices=('a','b'))
    cli.add_argument('--phases',nargs='*')
    cli.add_argument('--create',action='store_true')
    cli.add_argument('--jobs',type=int,choices=range(1,5),default=3)
    args=cli.parse_args()
    require(probe()==load(HERE/'environment.json'),'environment drift')
    phases=sorted(set(r['phase'] for r in queue().values()))
    require(not args.phases or set(args.phases)=={'P5.34'},'only the first or full review')
    ids=[i for i,r in queue().items() if not args.phases or r['phase'] in args.phases]
    tasks=endpoints(private=True)
    if args.run:
        with ThreadPoolExecutor(args.jobs) as pool:list(pool.map(lambda i:launch(i,tasks[i],args.run),ids))
        require(all((OUT/args.run/i/k/'result.json').exists() for i in ids
                    for k in ['old','reference']),'incomplete compiler records')
    else:
        rows=[x for i in ids for x in review(i,tasks[i],('a','b'))]
        base=HERE/'batches/P5.34' if args.phases else HERE/'provenance'
        compare({base/'compiler.csv':table(rows)},args.create)
        print(Counter(r['status'] for r in rows))
