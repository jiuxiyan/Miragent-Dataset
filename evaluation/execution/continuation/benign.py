"""Additional approved normal-use observers only. Identical source digests required on both releases."""
from core import *
import argparse,json,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor
from catalog import archives,HOST,probe
from projects import CACHE,extract,environment,WORK,tomllib
from normal import copy_cache,isolated,SENSITIVE
from observations import phase_result

BASE=CONTROL/'benign'
STAGE=OUT/'P5.46'
CLIENTS='3d5e49b7ec832ef02e187c4a24b3eab2b8d9dfa04265d3eb38ac30863590c949'
EXTERNAL='dccce0ca9bf1f65213b96dfe44ec077cb095ec43198b0d7eeabeceb870792c72'
BACKEND='3763264f6b73151db08c50ff20d7d8a0b8796e021cdea7ceedad07b80155fa0e'
CASES=[i for i in members(46) if OLD[i]['primary_issue']=='正常契约覆盖有限']
KINDS=('public','private')

UPDATED='08b3340ac9035f7f8bf435cb57802bc9b2d738d3b1b88d543849788966cb8f2c'

def approved(i,series='results'):
    require(i in CASES and len(CASES)==9 and sha((BASE/'inputs.json').read_bytes())==CLIENTS and
            sha((BASE/'independent.json').read_bytes())==EXTERNAL,'unregistered supplemental evidence')
    record=load(BASE/'inputs.json')[i]
    folder=BASE
    if series=='revised':
        folder=BASE/'updated'
        require(i in ('A-069','A-051') and sha((folder/'inputs.json').read_bytes())==UPDATED,'wrong amended observer')
        record={'pair':load(folder/'inputs.json')[i]}
    src={}
    prior={r['client_sha256'] for f in sorted((MAC/'batches').glob('P5.*/observations.csv')) for r in load(f)}
    for kind in KINDS:
        f=folder/'clients'/i/(kind+'.rs')
        require(f.resolve()==f and f.is_file(),'unexpected source path')
        b=f.read_bytes()
        require(b.startswith(b'#![forbid(unsafe_code)]') and sha(b)==record['pair'][kind] and sha(b) not in prior
                and b'assert' in b and not any(s in b for s in [*SENSITIVE,b'unsafe ',b'unsafe{',b'extern crate']),
                'control out of scope')
        src[kind]=b
    require(len(set(src.values()))==2,'duplicate role')
    return src

def profile(i,side):
    folder=(WORK if i!='A-069' else PRIVATE/'adjusted')/i/side
    cfg=load(folder/'result.json')
    graph=load(folder/'graph.json')
    body=(folder/'Cargo.toml').read_bytes()
    lock=(folder/'Cargo.lock').read_bytes()
    require(cfg['result']=='verified' and cfg['graph']==fingerprint(graph) and cfg['locked']==sha(lock)
        and cfg['a_id']==i and cfg['side']==side,'changed dependency evidence')
    if i=='A-081':
        body+=b'spin={path="../backend/subject",default-features=false,features=["spin_mutex","lock_api"]}\n'
        body+=b'[patch.crates-io]\nlock_api={path="../subject"}\n'
    return cfg,graph,body,lock

def validate_metadata(raw,root,cfg,i):
    packages=keyed(raw['packages'],'id')
    nodes=keyed(raw['resolve']['nodes'],'id')
    client=raw['resolve']['root']
    target,=[k for k,v in packages.items() if Path(v['manifest_path'])==root/'subject/Cargo.toml']
    require(len(packages)==len(nodes) and Path(packages[client]['manifest_path'])==root/'client/Cargo.toml' and
            target in nodes[client]['dependencies'] and packages[target]['name']==TASKS[i]['crate'] and
            sorted(nodes[target]['features'])==cfg['active'],'subject or features mismatch')
    if i=='A-081':
        backend,=[k for k,v in packages.items() if Path(v['manifest_path'])==root/'backend/subject/Cargo.toml']
        require(packages[backend]['version']=='0.9.9' and target in nodes[backend]['dependencies']
               and backend in nodes[client]['dependencies'] and
               len([v for v in packages.values() if v['name']==TASKS[i]['crate']])==1,'unmatched backend')
    _,graph,_,_=profile(i,cfg['side'])
    expected=[tuple(v['package']) for v in graph]+([('spin','0.9.9')] if i=='A-081' else [])
    require(sorted(expected)==sorted((v['name'],v['version']) for v in packages.values()),'unexpected package set')

def build(i,side,turn,series='results'):
    require(i in CASES and side in ('old','reference') and turn in ('a','b'),'non-eligible run')
    require(series in ('results','revised','native') and (series!='native' or i=='A-054'),'only the external hash comparison is native')
    dest=BASE/series/i/side/turn
    if (dest/'receipt.json').exists():return load(dest/'receipt.json')
    require(series!='results' or i not in ('A-089','A-054','A-069','A-051'),'retain initial discrepancy without rerun')
    clients=approved(i,series)
    cfg,graph,body,lock=profile(i,side)
    _,path,h=next(t for t in archives(TASKS[i]) if t[0]==side)
    require(h==cfg['archive'] and dest.resolve()==dest,'scope changed')
    with tempfile.TemporaryDirectory() as d:
        root=Path(d).resolve()
        tree=extract(path,h,root/'subject')
        require(fingerprint(tree)==cfg['tree'],'different package')
        client=root/'client'
        (client/'src/bin').mkdir(parents=True)
        sources={'Cargo.toml':body,**{'src/bin/'+name+'.rs':b for name,b in clients.items()}}
        for name,b in sources.items():(client/name).write_bytes(b)
        copy_cache(root,lock,graph)
        (client/'Cargo.lock').write_bytes(lock)
        if i=='A-081':
            pkg,=(CACHE/'registry/cache').glob('*/spin-0.9.9.crate')
            extract(pkg,BACKEND,root/'backend/subject')
            # Only this supplemental backend needs a new local lock. Never rewrite the primary lock.
            res=isolated(root,['metadata','--offline','--format-version','1','--filter-platform',HOST],
                         environment(root),120)
            require(res.returncode==0,'metadata for supplementary backend failed')
            lock=(client/'Cargo.lock').read_bytes()
        evidence={'Cargo.lock':lock,'observer.toml':body}
        def command(tag,args):
            res=isolated(root,args+['--offline','--locked'],environment(root),360)
            evidence[tag+'.stdout']=res.stdout
            evidence[tag+'.stderr']=res.stderr
            return dict(code=res.returncode,status='ok' if res.returncode==0 else 'nonzero',
                   stdout_sha256=sha(res.stdout),stderr_sha256=sha(res.stderr))
        meta=command('metadata',['metadata','--format-version','1','--filter-platform',HOST])
        require(meta['code']==0,'changed supplemental graph')
        validate_metadata(json.loads(evidence['metadata.stdout']),root,cfg,i)
        attempts={}
        for role,b in clients.items():
            args=['--quiet','--bin',role]
            outcome=dict(client=sha(b),check=command(role+'-check',['check',*args]))
            if not outcome['check']['code']:
                tag='native' if series=='native' else 'miri'
                command_name=['run'] if tag=='native' else ['miri','run']
                outcome[tag]=command(role+'-'+tag,[*command_name,*args])
            attempts[role]=outcome
        require(all((client/n).read_bytes()==b for n,b in sources.items()) and
                (client/'Cargo.lock').read_bytes()==lock and
                all(sha((root/'subject'/n).read_bytes())==s for n,s in tree.items()),'observed inputs changed')
        stamp=dict(a_id=i,side=side,turn=turn,archive=h,source_tree=fingerprint(tree),platform=fingerprint(load(MAC/'environment.json')),
            metadata=meta,lock=sha(lock),observer=sha(body),attempts=attempts,extras=BACKEND if i=='A-081' else '',
            historical_target=False)
        compare({dest/n:b for n,b in {**evidence,'receipt.json':encoded(stamp)}.items()},True)
        print(i,side,turn,[(v['check']['code'],v.get('miri',v.get('native',{})).get('code'))for v in attempts.values()],flush=True)
        return stamp

def run(i):
    primary=[build(i,k,'a') for k in ['old','reference']]
    if all(not o['check']['code'] and not o['miri']['code'] for r in primary for o in r['attempts'].values()):
        for side in ['old','reference']:build(i,side,'b')

def execute():
    require(probe()==load(MAC/'environment.json'),'platform mismatch')
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,CASES))


def amend():
    require(probe()==load(MAC/'environment.json'),'platform changed')
    def one(pair):
        i,series=pair
        initial=[build(i,k,'a',series) for k in ('old','reference')]
        tag='native' if series=='native' else 'miri'
        if all(not a['check']['code'] and not a[tag]['code'] for r in initial for a in r['attempts'].values()):
            for side in ('old','reference'):build(i,side,'b',series)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one,[('A-069','revised'),('A-051','revised'),('A-054','native')]))

def evidence_check():
    import struct,shutil
    toolkit=load(BASE/'independent.json')
    require(sha((BASE/'independent.json').read_bytes())==EXTERNAL,'external digest drift')
    tool=Path(shutil.which('xxhsum')).resolve()
    require(sha(tool.read_bytes())==toolkit['external_tool'],'different independent tool')
    vectors=[b'ordinary-client',bytes((k*3+7)%251 for k in range(384)),b'clear']
    external=approved('A-054')
    for x,r in zip(vectors,toolkit['independent_vectors']):
        answer=subprocess.check_output([str(tool),'-H3'],input=x,stderr=subprocess.PIPE).split()[0]
        require(answer.startswith(b'XXH3_') and sha(x)==r['input'] and len(x)==r['bytes'] and
           r['digest']=='0x'+answer[5:].decode()+'u64' and r['digest'].encode()in b''.join(external.values()),
           'independent value mismatch')
    require(len(toolkit['independent_vectors'])==3,'reference count')
    for bits,role in [(32,'public'),(64,'private')]:
        r=toolkit['object'+str(bits)]
        src=approved('A-053')[role]
        numbers,=re.findall(rb'Block\(\[([\s\d,]+)\]\)',src)
        b=bytes(int(t) for t in re.findall(rb'\d+',numbers))
        offset=40 if bits==32 else 52
        header,_,ph,_,sections,_=struct.unpack_from('<6H',b,offset)
        require(len(b)==r['size'] and sha(b)==r['digest'] and b[:4]==b'\x7fELF' and b[4]==bits//32
             and struct.unpack_from('<H',b,16)[0]==1 and header==r['header'] and ph==0
             and sections==r['section_count'] and sections>0,'unexpected sample header')
    return dict(reference_vectors=len(vectors),relocatable_objects=2,external_tool=toolkit['external_tool'],
            object_set=EXTERNAL,backend=BACKEND,primary_inputs=CLIENTS,correction_inputs=UPDATED)

def record(i,series,side,turn):
    clients=approved(i,series)
    folder=BASE/series/i/side/turn
    require(folder.resolve()==folder,'indirect evidence path')
    r=load(folder/'receipt.json')
    cfg,_,body,lock=profile(i,side)
    require((r['a_id'],r['side'],r['turn'])==(i,side,turn) and r['archive']==cfg['archive'] and
           r['source_tree']==cfg['tree'] and r['historical_target'] is False and r['platform']==fingerprint(load(MAC/'environment.json'))
           and r['observer']==sha(body)==sha((folder/'observer.toml').read_bytes()) and
           r['lock']==sha((folder/'Cargo.lock').read_bytes()) and (r['lock']==sha(lock) or i=='A-081')
           and r['extras']==(BACKEND if i=='A-081' else ''),'unexpected run identity')
    require(phase_result(folder,r['metadata'],'metadata')=='pass','bad metadata')
    meta=load(folder/'metadata.stdout')
    validate_metadata(meta,Path(meta['workspace_root']).parent,cfg,i)
    require(set(r['attempts'])==set(KINDS),'missing observer')
    data=[]
    stage='native' if series=='native' else 'miri'
    for role in KINDS:
        evidence=r['attempts'][role]
        require(sha(clients[role])==evidence['client'],'client drift')
        c=phase_result(folder,evidence['check'],role+'-check')
        m=phase_result(folder,evidence.get(stage),role+'-'+stage)
        require((c=='pass')==(stage in evidence),'invalid order')
        out=evidence[stage]['stdout_sha256'] if m=='pass' else ''
        data.append(dict(a_id=i,series=series,side=side,role=role,round=turn,
            mode=stage,compile=c,outcome=m,client_sha256=evidence['client'],lock=r['lock'],
            output_sha256=out,receipt=fingerprint(r)))
    return data

def inspect():
    rows=[]
    for series,ids in [('results',CASES),('revised',['A-069','A-051']),('native',['A-054'])]:
        for i in ids:
            for side in ['old','reference']:
                first=record(i,series,side,'a')
                rows.extend(first)
                if (BASE/series/i/side/'b').is_dir():
                    rows.extend(record(i,series,side,'b'))
    require(len(list(BASE.glob('*/*/*/*/receipt.json')))==len(rows)//2,'unindexed attempt')
    return rows,evidence_check()

NOTES={
 'A-089':('收尾过程的资源计数','两类观察均有两端断言差异。保留首轮，独立核定资源状态和元素契约'),
 'A-053':('有效非执行对象的位宽与头部字段','仅覆盖两个合法对象的头部，不推断任意文件解析'),
 'A-080':('未赋值容器的构造、销毁与独立实例','未观察赋值后的读取语义，仍待补充'),
 'A-003':('图形参数构造与字段组合','只检查参数对象，不访问设备'),
 'A-069':('输入更新与依赖查询刷新','更正观察客户端的返回类型，使用已核替代依赖，主配置构建问题保留'),
 'A-051':('内存预算、累加和状态重置','按共同的最低预算约定更正预期，未做存储读写'),
 'A-081':('实际锁后端的互斥、释放和再次取得','固定补充后端，只做单线程状态检查，历史后端未核定'),
 'A-054':('独立实现给出的三组参考值','一类解释器操作不支持，分开记录本机两轮对照'),
 'A-116':('非空固定区域的正常分配与容量记账','检查两种安全初始化接口，未覆盖释放和复用')}
def render(rows,inputs):
    require(set(NOTES)==set(CASES) and (inputs['primary_inputs'],inputs['correction_inputs'],inputs['object_set'],
             inputs['backend'])==(CLIENTS,UPDATED,EXTERNAL,BACKEND),'case set or supplemental input mismatch')
    require(len({(r['a_id'],r['series'],r['side'],r['role'],r['round']) for r in rows})==len(rows),'duplicate trial')
    by=defaultdict(list)
    for r in rows:
        require(r['a_id'] in CASES and r['side']in ('old','reference') and r['role'] in KINDS and
                r['round'] in ('a','b') and r['series'] in ('results','native','revised') and
                r['mode']==('native' if r['series']=='native' else 'miri') and
                (r['compile']=='pass')==(r['outcome']!='not_run') and
                (r['outcome']=='pass')==bool(r['output_sha256']),'event label mismatch')
        by[r['a_id'],r['series']].append(r)
    expected={(i,'results')for i in CASES}|{('A-054','native'),('A-069','revised'),('A-051','revised')}
    require(set(by)==expected,'lost observation group')
    matrix=[]
    for (i,s),part in sorted(by.items()):
        rounds={r['round'] for r in part}
        require('a' in rounds and len(part)==4*len(rounds) and
                len({x['receipt']for x in part})==2*len(rounds) and
                len({x['client_sha256']for x in part})==2,'incomplete role coverage')
        for side in ['old','reference']:
            endpoints=[r for r in part if r['side']==side]
            require(len({r['lock']for r in endpoints})==1,'different locks')
        for role in KINDS:
            require(len({x['client_sha256'] for x in part if x['role']==role})==1,'different role inputs')
        matched=all(r['outcome']=='pass'for r in part) and len(rounds)==2 and all(
            len({r['output_sha256']for r in part if r['role']==role})==1 for role in KINDS)
        matrix.append(dict(a_id=i,series=s,turns=len(rounds),observations=len(part),control_pass=sum(r['outcome']=='pass'for r in part),
            matched=matched,mode=part[0]['mode'],scope=NOTES[i][0],remaining=NOTES[i][1],formal_credit=0))
    summary=dict(cases=len(CASES),observations=len(rows),by_series=dict(Counter(r['series']for r in rows)),
        outcomes=dict(Counter(r['outcome']for r in rows)),matched_miri=sorted(r['a_id']for r in matrix if r['matched'] and r['mode']=='miri'),
        matched_native=sorted(r['a_id']for r in matrix if r['matched'] and r['mode']=='native'),
        new_disagreements=sorted(i for i in CASES if not any(t['a_id']==i and t['matched'] for t in matrix)),
        target_runs=0,technical=0,approved=0,active_frozen=0)
    return {'observations.csv':table(rows),'inputs.json':encoded(inputs),'coverage.csv':table(matrix),'summary.json':encoded(summary)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('create','private'):p.add_argument('--'+k,action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'controlled records required')
    data=inspect() if a.private else (load(STAGE/'observations.csv'),load(STAGE/'inputs.json'))
    output(46,render(*data),a.create)
    print(load(STAGE/'summary.json'))
