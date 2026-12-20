"""P5.3 normal regressions. Verify only. No archived clients or target runs."""
from collections import Counter
import copy
import csv
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import argparse
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from screen import EV, P5, PRIVATE, digest, require, snapshot, project, vis
from stage import tomllib

SCOPE = ("A-005","A-008","A-036","A-042","A-084","A-118")
ADAPTED = {"A-005","A-036"}
HOST = "aarch64-apple-darwin"
LAUNCHER = "7e707a39415212ed80a259386256cb2cba6547ce66b8b3c71af6e41e9fa0375d"
ANCHOR = "14a7585d2a343527017f665a407a3a8418baae0998979572f6b64b2e0191da1f"
EXPECTED = {
    "A-008":["alloc","default"],
    "A-042":["safe-decode","safe-encode","std"]
}
SOURCE = EV/'data/endpoints.csv'
SIDES = ["old","reference"]


def json_bytes(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


def emit(obj):
    return (json.dumps(obj,indent=2,sort_keys=True)+'\n').encode()


def archive_digest(path, key):
    require(path.is_file() and not path.is_symlink(),'wrong package')
    blob=path.read_bytes()
    require(digest(blob)==key,'archive drift')
    rows={}
    decls=set()
    with tarfile.open(fileobj=io.BytesIO(blob), mode='r:gz') as z:
        for entry in z:
            prefix, _, rel=entry.name.partition('/')
            require(prefix==path.stem and rel and rel not in rows and entry.isfile()
                    and PurePosixPath(rel).as_posix()==rel and not rel.startswith('/')
                    and '..' not in rel.split('/') and chr(92) not in rel,'unexpected member')
            data=z.extractfile(entry).read()
            rows[rel]=digest(data)
            if rel.startswith('src/') and rel.endswith('.rs') and path.stem.startswith(('bra-','i_tree-')):
                syntax=vis.mask(data.decode('utf-8-sig'))
                decls.update(re.findall(r'\bpub\s+(?:type|struct)\s+(GreedyAccessReader|GreedyBufReader|Tree|KeyExpTree)\b',syntax))
            if rel=='Cargo.toml':
                meta=tomllib.loads(data.decode('utf-8-sig'))
                require(not meta['package'].get('build') and not meta.get('lib',{}).get('proc-macro'),
                        'build hook')
    require('Cargo.toml' in rows and 'src/lib.rs' in rows and 'build.rs' not in rows,'manifest')
    return digest(json_bytes(rows)),decls


def identity(row,end,with_reference):
    i,s=row['a_id'],row['side']
    require(i in SCOPE and s in SIDES,'unexpected case')
    key='source_sha256' if s=='old' else 'reference_sha256'
    ver=end['version' if s=='old' else 'reference_endpoint']
    require(row['archive_sha256']==end[key] and row['crate']==end['crate'] and row['version']==ver,'release')
    adapt=i in ADAPTED and s=='reference'
    active={'client':['adapt'] if adapt else [],end['crate']:EXPECTED.get(i,[])}
    require(row['adapt'] is adapt and row['active']==active and
            row['default_features'] is (i in {'A-005','A-008','A-084'}),'feature or client drift')
    if s=='old' or with_reference:
        root=EV.parent/"Miragent-A120/cases"/i/'source' if s=='old' else EV.parent/'reference'
        tree,decls=archive_digest(root/(row['crate']+'-'+ver+'.crate'),end[key])
        require(tree==row['subject_tree_sha256'],'subject drift')
        if i in ADAPTED:
            names={'A-005':['GreedyBufReader','GreedyAccessReader'],'A-036':['Tree','KeyExpTree']}[i]
            require(decls=={names[int(adapt)]},'API declaration evidence changed')


def raw_receipt(record,private):
    require(digest((private/(record['a_id']+'.rs')).read_bytes())==record['test_sha256'],'test drift')
    steps=record['phases']
    require([x['phase'] for x in steps]==['metadata','check','miri'],'phase order')
    require(record['matched']==(all(s['exit_code']==0 for s in steps)
            and steps[-1]['stdout']=='verified\n'),'internal outcome')
    if not record['matched']:
        require(record['a_id']=='A-036' and record['side']=='reference' and
                'assertion' in steps[-1]['stderr'].lower() and 'panicked' in steps[-1]['stderr'].lower()
                and 'undefined behavior' not in steps[-1]['stderr'].lower(),'unexpected disagreement')
    meta=json.loads(steps[0]['stdout'])
    wd=Path(meta['workspace_root']).parent
    require(wd.is_absolute() and len(wd.parts)>3,'worktree location')
    packs={x['name']:x for x in meta['packages']}
    require(len(meta['packages'])==len(packs)==2,'unexpected closure')
    nodes={n['id']:n for n in meta['resolve']['nodes']}
    client,subject=packs['review-positive'],packs[record['crate']]
    require(meta['resolve']['root']==client['id'] and nodes[client['id']]['dependencies']==[subject['id']]
            and nodes[subject['id']]['dependencies']==[],'unexpected edge')
    for role,pkg in [('client',client),('subject',subject)]:
        ref=role if role=='client' else pkg['name']
        require(pkg['source'] is None and Path(pkg['manifest_path'])==wd/role/'Cargo.toml'
                and sorted(nodes[pkg['id']]['features'])==record['active'][ref]
                and not any(set(t['kind'])&{'custom-build','proc-macro'} for t in pkg['targets']),
                'package edge')
        files=[Path(t['src_path']) for t in pkg['targets'] if ('bin' if role=='client' else 'lib') in t['kind']]
        require(files==[wd/role/'src'/('main.rs' if role=='client' else 'lib.rs')],'entry drift')
    require(subject['version']==record['version'],'endpoint drift')
    require(digest(record['lock'].encode())==record['lock_sha256'],'lock drift')
    lock=tomllib.loads(record['lock'])['package']
    require(len(lock)==2 and {(p['name'],p['version']) for p in lock}=={(record['crate'],record['version']),
           ('review-positive','0.0.0')} and not any('source' in p for p in lock),'lock scope')
    normalized=copy.deepcopy(record)
    for step in normalized['phases']:
        command=step['command']
        require('--offline' in command and '--locked' in command,'command drift')
        require(type(step.pop('elapsed_ms')) is int,'timing')
        for k in ('stdout','stderr'):
            step[k]=step[k].replace(str(wd),'$ARM')
    return normalized


def private_results(root):
    require(root.is_dir() and root.resolve()==root and digest((root/'exercise.py').read_bytes())==LAUNCHER,
            'evaluator mismatch')
    tools=None
    data={}
    for attempt,fname in enumerate(('trial1.jsonl','repeat.jsonl')):
        p=root/fname
        require(p.is_file() and p.resolve()==p, 'missing private receipt')
        for line in p.read_bytes().splitlines():
            record=json.loads(line)
            i,s=key=record['a_id'],record['side']
            require(i in SCOPE and s in SIDES,'unexpected case')
            norm=raw_receipt(record,root)
            if tools is None:
                tools=record['tools']
            require(tools==record['tools'],'changed tools')
            if attempt:
                require(key in data and i!='A-036' and data[key]['normalized']==norm and
                        data[key]['repeat_sha256'] is None,'unequal second run')
                data[key]['repeat_sha256']=digest(line)
                data[key]['repeat_ms']=sum(q['elapsed_ms'] for q in record['phases'])
                continue
            require(key not in data,'duplicate endpoint')
            row={k:record[k] for k in ('a_id','side','crate','version','archive_sha256','subject_tree_sha256',
                  'test_sha256','manifest_sha256','lock_sha256','active','default_features','adapt','matched')}
            row.update(scenario_id=i+'-P53-C',receipt_sha256=digest(line),repeat_sha256=None,
                       repeat_ms=None,normalized=norm,phases=[
                        dict(phase=x['phase'],exit_code=x['exit_code'],elapsed_ms=x['elapsed_ms'],
                             warnings=len(re.findall('(?m)^warning:',x['stderr']))) for x in record['phases']])
            data[key]=row
    for row in data.values():
        del row['normalized']
    return dict(profile='dev',target=HOST,miriflags='',rustflags='',seed='default',offline=True,
                tools=tools,launcher_sha256=LAUNCHER,scope='private_normal_controls',
                normalized_repeat_fields=['workspace_parent','elapsed_ms'],rows=list(data.values()))


def validate(obj,reference=False):
    require(obj['target']==HOST and obj['profile']=='dev' and obj['offline'] is True
            and obj['miriflags']==obj['rustflags']=='' and obj['seed']=='default' and
            obj['launcher_sha256']==LAUNCHER,'execution context')
    require(obj['tools']['miri']=='miri 0.1.0 (4f14395c37 2025-12-22)' and
            'commit-hash: 4f14395c37db4c1be874e6b0ace6721674223c22' in obj['tools']['rustc']
            and obj['tools']['cargo']=='cargo 1.94.0-nightly (3861f60f6 2025-12-19)','toolchain')
    require(digest(SOURCE.read_bytes())=='3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33',
            'endpoint table drift')
    endpoints=vis.read(SOURCE)
    old=vis.read(EV/'adjudication/controls.csv')
    public=[json.loads(s) for s in (EV/'execution/p3/controls/receipts.jsonl').read_text().splitlines()]
    rows=obj['rows']
    require([(r['a_id'],r['side']) for r in rows]==[(i,s) for i in SCOPE for s in SIDES],'scope mismatch')
    all_hashes=[]
    for r in rows:
        i=r['a_id']
        identity(r,endpoints[i],reference)
        require(r['scenario_id']==i+'-P53-C','scenario')
        require(r['test_sha256']!=old[i]['control_sha256'] and
                all(p['control_sha256']!=r['test_sha256'] for p in public),'reused client bytes')
        require([s['phase'] for s in r['phases']]==['metadata','check','miri'],'phase sequence')
        good=not(i=='A-036' and r['side']=='reference')
        require(all(type(s['exit_code']) is int and type(s['warnings']) is int and s['warnings']>=0 and
                    type(s['elapsed_ms']) is int and s['elapsed_ms']>=0 for s in r['phases']),'phase data')
        require([s['exit_code'] for s in r['phases']]==[0,0,0 if good else 101]
                and r['matched'] is good,'outcome')
        for k in ['manifest_sha256','lock_sha256','subject_tree_sha256','receipt_sha256','test_sha256']:
            require(re.fullmatch('[0-9a-f]{64}',r[k]),k)
        all_hashes.append(r['receipt_sha256'])
        if i=='A-036':
            require(r['repeat_ms'] is None and r['repeat_sha256'] is None,'unexpected retry')
        else:
            require(type(r['repeat_ms']) is int and r['repeat_ms']>0 and
                    re.fullmatch('[0-9a-f]{64}',r['repeat_sha256'] or ''),'missing second run')
            all_hashes.append(r['repeat_sha256'])
    require(len(set(all_hashes))==22,'receipt reuse')
    require(len({r['test_sha256'] for r in rows})==6,'client identity')
    for a,b in zip(rows[::2],rows[1::2]):
        require(a['test_sha256']==b['test_sha256'] and a['manifest_sha256']==b['manifest_sha256']
                and a['subject_tree_sha256']!=b['subject_tree_sha256'],'paired input binding')


def scenarios(runs):
    out=[]
    for a,b in zip(runs['rows'][::2],runs['rows'][1::2]):
        i=a['a_id']
        cfg={'A-005':'adapted_type','A-008':'default','A-036':'adapted_collection',
             'A-042':'std safe-encode safe-decode','A-084':'single_thread','A-118':'no_default little_endian'}[i]
        result='matched' if a['matched'] and b['matched'] else 'old_matched_reference_assertion_mismatch'
        out.append(dict(a_id=i,scenario_id=a['scenario_id'],role='private_regression',
                        configurations='dev '+HOST+' '+cfg,observations=result,evidence='receipts.json'))
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private',action='store_true')
    parser.add_argument('--reference',action='store_true')
    parser.add_argument('--create',action='store_true')
    args=parser.parse_args()
    full=private_results(PRIVATE.parent) if args.private else None
    saved=HERE/'receipts.json'
    if args.create:
        require(full is not None and args.reference,'full inputs required')
        validate(full,True)
        with saved.open('xb') as f:
            f.write(emit(full))
        with (HERE/'new_scenarios.csv').open('xb') as f:
            f.write(snapshot(scenarios(full)))
        print(digest(saved.read_bytes()))
        return
    require(digest(saved.read_bytes())==ANCHOR,'receipt snapshot changed')
    stored=json.loads(saved.read_bytes())
    validate(stored,args.reference)
    if full is not None:
        require(stored==full,'private record changed')
    require((HERE/'new_scenarios.csv').read_bytes()==snapshot(scenarios(stored)),'scenario drift')
    require(snapshot(project()[1])==(HERE/'visibility.csv').read_bytes(),'view drift')
    verify_decisions()
    print('6 held cases, 12 primary endpoints, 5 matched pairs, 1 disagreement, 10 repeat endpoints.')


def verify_decisions():
    cases=vis.read(HERE/'cases.csv')
    groups=vis.read(P5/'lineage/assignments.csv')
    require(set(cases)==set(SCOPE) and groups['A-118']['isolation_group']==groups['A-067']['isolation_group'],
            'membership')
    for i,r in cases.items():
        require(r['decision']=='hold' and all(r[k].strip() for k in
                ('finding','next_step','g1','g2','g3','g4','g5','g6')),'incomplete finding')
        require(r['status']==('阻塞' if i in ('A-008','A-036') else '待复核'),'wrong technical status')


if __name__=='__main__':
    main()
