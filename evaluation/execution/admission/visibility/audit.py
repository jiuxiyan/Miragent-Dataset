"""Read-only pilot input and regression audit. No client is invoked and no target is opened."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
EXEC=HERE.parents[1]
EV=EXEC.parent
BASE=EV.parent.parent/'Miragent-A120-private'
HELD=BASE/'p57-visibility'
PILOTS=EXEC/'next/pilots'
IDS=('A-119','A-062','A-075','A-074')
RUNTIME={'A-062','A-074'}
PINS={
    'execution/p5/visibility/audit.py':'6a23f99a31c23f19f74058fe87258d46013220e887de3a3119e22fef762d96a0',
    'execution/next/pilots/runtime/normal.py':'258e1da5f7a3ece02919f3c46cad4a67ae295a4db1e7db0b75ddea2641400d56',
    'review.py':'f62f78b162492adf3175cff6f5d35bc975033b392e08431f6c643dd542841556',
    'execution/next/pilots/runtime/receipts.json':'47d054d8b00e1a64441a884909acbcf571d4834ed77608faff8acd583182a4c6',
    'execution/next/pilots/compile/receipts.json':'a225fd7a80e7dbac327a6442fa5574cc5717847c42096837fe7bd6dd2ea591cf',
    'data/cases.jsonl':'c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1',
    'execution/p4/input-audit.csv':'0e8129a9dfd3dc5326b4f6fffa389dda9bdd2ade604d82eff82d0ee10991197e',
    'execution/p5/visibility/files.csv':'5762821e028aedf211b0758dc6122a7b8075577840cdd3373980884948ccbba2',
    'execution/next/pilots/runtime/visibility.csv':'5d467ea24aa497c433bf0640795ac5f8556e915970a1eedf1fb533adebdd50a4',
    'execution/next/pilots/compile/visibility.csv':'3edb887c7da290895881bf046f1df5dfbbb56726b31dd888bb2188ebe64a6051',
    'execution/P5-PILOT-SCOPE.csv':'384d6596c9ec28e129cc42c9eb40410f07ae79b0ac276ddd4bc497409268395d',
    'execution/next/v1-candidate.2/scenarios.csv':'5e26a7fb008bc9c6835cf6c29463c1673741cd57d7e9e4e8941dbe5bcdc5285a',
}


def need(cond,why):
    if not cond: raise ValueError(why)


def sha(b):
    return sha256(b).hexdigest()


def pinned(rel):
    p=EV/rel
    need(p.resolve()==p,'indirect input')
    blob=p.read_bytes()
    need(sha(blob)==PINS[rel],'pinned input changed')
    return blob


def helper(rel,name):
    pinned(rel)
    spec=importlib.util.spec_from_file_location(name,EV/rel)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sys.path.insert(0,str(EV))
VIS=helper('execution/p5/visibility/audit.py','p5_source_scope')
RT=helper('execution/next/pilots/runtime/normal.py','p52_projection')
REVIEW=helper('review.py','p5_eligibility')


def read(rel):
    return list(csv.DictReader(io.StringIO(pinned('execution/'+rel).decode('utf-8-sig'))))


def csv_bytes(rows):
    out=io.StringIO()
    w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode('utf-8-sig')


def packed(x):
    return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()


def blank(s):
    return re.sub(rb'[^\r\n]',b' ',s)


def compile_view(i,fid,n,src):
    """Fixed old releases only. Remove test modules, examples and URL fragments from comments."""
    text=src.decode()
    lines=text.splitlines(keepends=True)
    masked=VIS.mask(text)
    syntax=masked.splitlines(keepends=True)
    need(len(lines)==len(syntax) and len(text)==len(masked),'lexical offsets')
    if (i,fid)==('A-075','F08'):
        need(n=='src/tests.rs' and len(VIS.TEST.findall(masked))==16,'test file')
        return None,Counter(test=len(lines))
    removed=set()
    if i=='A-075':
        for start,end in VIS.module_spans(masked):
            a=text.count('\n',0,start)
            b=text.count('\n',0,end-1)
            need(lines[a].strip()=='#[cfg(test)]' and lines[b].strip()=='}','module span')
            removed.update(range(a,b+1))
        if fid=='F03':
            need([x.strip() for x in lines[48:51]]==['#[cfg(test)]','#[macro_use]','mod tests;'],
                 'external module gate')
            removed.update(range(48,51))
    region=Counter()
    out=[]
    fence=False
    for k,line in enumerate(lines):
        raw=line.encode()
        if k in removed:
            need(not fence,'test module inside doc')
            region['test']+=1
            out.append(blank(raw))
            continue
        marker=bool(VIS.FENCE.match(line))
        urls=list(VIS.URL.finditer(line))
        if marker or fence or urls:
            need(not syntax[k].strip(),'masking non-comment text')
            need(not re.search(r'copyright|licen[cs]e',line,re.I),'legal notice')
        for link in urls:
            if VIS.url_kind(link.group())=='focused_links':
                need(i=='A-119' and link.group().startswith('https://github.com/rust-lang/rust/'),'upstream scope')
                region['upstream']+=1
        if marker or fence:
            need(line.strip().startswith(('///','//!')),'fenced text boundary')
            if marker: fence=not fence
            region['example']+=1
            out.append(blank(raw))
        elif urls:
            region['link']+=1
            for link in reversed(urls):
                a=len(line[:link.start()].encode())
                b=len(line[:link.end()].encode())
                raw=raw[:a]+blank(raw[a:b])+raw[b:]
            out.append(raw)
        else:
            out.append(raw)
    need(not fence,'unbalanced documentation')
    projected=b''.join(out)
    # Compare non-comment code outside intentionally excluded test lines.
    new_code=VIS.mask(projected.decode()).splitlines()
    need(len(new_code)==len(syntax),'line count')
    for k,after in enumerate(new_code):
        before='' if k in removed else syntax[k].strip()
        need(after.strip()==before, 'production tokens changed')
    return projected,region


def validate(c,n,src,view):
    need(len(src)==len(view) and [j for j,b in enumerate(src) if b in (10,13)]==
         [j for j,b in enumerate(view) if b in (10,13)],'offset drift')
    need(all(a==b or b==32 for a,b in zip(src,view)),'unexpected insertion')
    content=view.decode()
    REVIEW.check_visibility(c,n+'\n'+content)
    code=VIS.mask(content)
    need(not (VIS.TEST.search(code) or VIS.GATE.search(code) or VIS.FENCE.search(content)
              or VIS.INCLUDE.search(code) or VIS.ADVISORY.search(content)
              or VIS.literal(content,c['reference_endpoint'])),'remaining non-source information')
    urls=VIS.URL.findall(content)
    if c['a_id']=='A-074':
        need(view==src and len(urls)==1 and VIS.url_kind(urls[0])=='license_links','preserve notice')
    else:
        need(not urls,'link retained')


def views():
    checks={r['a_id']:r for r in read('p4/input-audit.csv')}
    masks={(r['a_id'],r['file_id']):r for r in read('p5/visibility/files.csv')}
    rt={(r['a_id'],r['file_id']):r for r in read('next/pilots/runtime/visibility.csv')}
    comp={r['a_id']:r for r in read('next/pilots/compile/visibility.csv')}
    catalog={x['a_id']:x for x in map(json.loads,pinned('data/cases.jsonl').splitlines())}
    files=[]
    trees={}
    for i in IDS:
        c=catalog[i]
        inv=VIS.old_files(c,checks[i])
        if i not in RUNTIME:
            need(comp[i]['source_list_sha256']==checks[i]['source_list_sha256'],'old input set')
        trees[i]={}
        for j,(n,b) in enumerate(inv,1):
            fid='F%02d'%j
            if i in RUNTIME:
                v,r=RT.project(b,masks[i,fid])
                need({k:str(x) for k,x in r.items()}==rt[i,fid],'runtime projection changed')
                counts=Counter(test=r['test_lines'],example=r['example_lines'],
                               link=r['link_lines'],external=r['external_lines'])
            else:
                v,counts=compile_view(i,fid,n,b)
            if v is not None:
                validate(c,n,b,v)
                trees[i][n]=v
            files.append(dict(a_id=i,file_id=fid,original_sha256=sha(b),
                         projected_sha256='' if v is None else sha(v),
                         handling='excluded' if v is None else ('unchanged' if b==v else 'masked'),
                         test_lines=counts['test'],example_lines=counts['example'],link_lines=counts['link'],
                         external_lines=counts['external'],upstream_links=counts['upstream'],
                         license_links_retained=int(i=='A-074'),export='withheld'))
    need(len(files)==25 and sum(len(d) for d in trees.values())==24,'file count')
    need(sum(r['upstream_links'] for r in files)==2,'reviewed external references')
    return files,trees


def tokens(blob,main=False):
    code=VIS.mask(blob.decode('utf-8-sig'))
    if main:
        start=re.search(r'\bfn\s+main\s*\(\s*\)\s*\{',code)
        need(start,'missing client entry')
        code=code[start.end():]
    return re.findall(r'[A-Za-z_]\w*|\d+|[^\s\w]',code)


def windows(seq):
    return {tuple(seq[j:j+16]) for j in range(len(seq)-15)}


def labels(blob):
    code=VIS.mask(blob.decode('utf-8-sig'))
    return set(re.findall(r'(?:\.|::)\s*([A-Za-z_]\w*)(?:\s*::\s*<[^>]*>)?\s*\(',code))


def comparison(public,secret,views):
    need(sha(public)!=sha(secret) and secret.strip() and public.strip(),'reused client')
    a,b=labels(public),labels(secret)
    need(a and b and b-a,'missing distinct operation marker')
    old=windows(tokens(public,True))
    private=windows(tokens(secret,True))
    need(old and private,'insufficient span')
    need(not old.intersection(private),'inspect client main-body overlap')
    whole=windows(tokens(secret))
    for item in views.values():
        need(sha(item)!=sha(secret) and secret.strip() not in item,'client visible')
        need(not whole.intersection(windows(tokens(item))),'inspect potential copied fragment')
    return ('distinct' if not a&b else 'partial')


def receipt_pair(i):
    mode='runtime' if i in RUNTIME else 'compile'
    prior=json.loads(pinned('execution/next/pilots/'+mode+'/receipts.json'))
    reports=[r for r in prior['rows'] if r['a_id']==i and r['side'] in ('old','reference')]
    counts=Counter()
    clients={}
    for r in reports:
        side=r['side']
        if i in RUNTIME:
            role={i+'-P1':'legal_control',i+'-P2':'private_regression'}[r['scenario_id']]
            profile=r['profile']
            phases=r['stages']
            need(phases[-1]['output_matched'] is True,'runtime control')
        else:
            role=r['role']
            profile=prior['profile']
            phases=r['phases']
            need(r['matched'] is True,'compile-track control')
        need([x['stage'] for x in phases]==['metadata','check','miri'] and
             all(x['code']==0 for x in phases),'phase results')
        need(clients.setdefault(role,r['client_sha256'])==r['client_sha256'],'mixed clients')
        counts[(profile,side,role)]+=1
    need(counts==Counter((p,s,k) for p in (['dev','release'] if i in RUNTIME else ['dev'])
                         for s in ['old','reference'] for k in ['legal_control','private_regression']),
         'client coverage')
    need(len(set(clients.values()))==2,'reused client')
    return clients,len(reports)


def overlap(trees,private):
    data=[]
    if not private:
        stored=(HERE/"overlap.csv").read_bytes()
        need(sha(stored)=='2fb5521f48bc00497d7956497fe722d1b1050bd649d9a3cc85d62296b8c7e7fd',
             'stored private review changed')
        previous={r['a_id']:r for r in csv.DictReader(io.StringIO(stored.decode("utf-8-sig")))}
    for i in IDS:
        clients,observations=receipt_pair(i)
        public=(EV/'adjudication/public-controls' if i in RUNTIME else PILOTS/'compile')/(i+'.rs')
        shown=public.read_bytes()
        need(sha(shown)==clients['legal_control'],'changed public client')
        # Only coarse evidence classes leave the evaluator. No literals or API lists.
        if private:
            file=BASE/('independent-p2' if i in RUNTIME else 'p52-compile')/(i+'.rs')
            need(file.is_file() and file.resolve()==file,'private client path')
            hidden=file.read_bytes()
            need(sha(hidden)==clients['private_regression'],'changed private client')
            expected=comparison(shown,hidden,trees[i])
        else:
            expected=previous[i]['call_label_overlap']
        data.append(dict(a_id=i,paired_control_endpoints=observations,client_hashes='distinct',
                         call_label_overlap=expected,main_shared_16_tokens='none_observed',
                         source_shared_16_tokens='none_observed',exact_private_source='none_observed',
                         semantic_independence='needs_review',approval='none'))
    return csv_bytes(data)


def view_bytes(trees):
    root={}
    for i,files in trees.items():
        for n,b in files.items():
            name=Path(n)
            need(n==name.as_posix() and not name.is_absolute() and '..' not in name.parts and
                 len(name.parts)>1 and name.parts[0]=='src' and name.suffix=='.rs','scope')
            root[Path(i)/name]=b
    return root


def inspect_private(folder,expected):
    need(not folder.is_symlink() and folder.is_dir() and folder.resolve()==folder,'invalid private root')
    present={}
    dirs=set()
    for f in folder.rglob('*'):
        need(not f.is_symlink(),'symlink in held inputs')
        if f.is_dir():
            dirs.add(f.relative_to(folder))
        else:
            need(f.is_file() and f.stat().st_nlink==1,'invalid source file')
            need(f.relative_to(folder) in expected,'unlisted input')
            present[f.relative_to(folder)]=f.read_bytes()
    need(dirs=={d for n in expected for d in n.parents if d!=Path('.')} and present==expected,
         'held input mismatch')


def write_private(folder,expected):
    need(not folder.exists() and not folder.is_symlink() and folder.parent.resolve()==folder.parent,
         'fresh directory required')
    folder.mkdir(mode=0o700)
    for n,b in expected.items():
        f=folder/n
        f.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        with f.open('xb') as stream:stream.write(b)
    inspect_private(folder,expected)


def write_or_verify(create=False,check_private=False):
    files,trees=views()
    clients=overlap(trees,check_private or create)
    if create or check_private:
        need(all(not (BASE/'cases'/i/name).exists() for i in IDS for name in ['record.json','decision.json']),
             'additional material requires separate review')
        if create:write_private(HELD,view_bytes(trees))
        else:inspect_private(HELD,view_bytes(trees))
    return files,trees,clients


def cases():
    # Qualitative judgments. Interpret only the reviewed public and private client pairs.
    text={
        'A-119':(
            '两处重点链接均为 Rust 上游背景引用。已隔离链接与示例。两类客户端接触相近的数据语义，调用名集合未见交集。',
            '核对去链接后的说明是否仍完整，确认正常输入下不同处理方向能否独立揭示行为退化。',
            '7 份旧端源文件均保留。屏蔽示例 113 行及外链 5 行。最终诊断与检索内容未获审定。',
            '公开回归关注正常往返，私有观察补充状态变化维度。调用名分离不证明覆盖互补，尚需语义复核。'),
        'A-062':(
            '9 份输入逐文件与 P5.2 屏蔽摘要一致。两类客户端共享基础操作，后续状态的观察范围不同。',
            '审查脱敏源码与最终诊断的对应关系，单独判断公开对照与私有回归的语义交集。',
            '保留 9 份旧端源码的字节长度与换行偏移，测试、示例、外链和文档引入均已屏蔽。未纳入最终诊断或检索资料。',
            '私有观察补充操作间一致性，基础操作有交集。两种构建配置的正常观察仍不能替代主目标或确认语义独立。'),
        'A-075':(
            '单独的测试文件已按模块关系剔除，另屏蔽三个测试条件模块。两类客户端触及相同抽象，观察范围部分互补。',
            '确认生产边界与文档保留范围，核实补充观察是否符合单线程或更广的任务契约。',
            '8 份旧端源中保留 7 份，原件中的 16 个测试属性均位于剔除文件内。另屏蔽示例 186 行及 1 行链接。待复核最终诊断与检索内容。',
            '单线程初始化与读取是共同基础，私有观察增加不同状态的可区分性。未覆盖跨线程行为，独立性须按适用契约裁定。'),
        'A-074':(
            '旧端唯一源文件原样保留，唯一链接为许可声明。两类客户端调用有交集，附加观察与公开值检查侧重不同。',
            '核实最终诊断、接口可见范围以及正常使用时的状态和资源语义，另行裁定争议派生场景。',
            '源文件与发行包逐字节相同，保留许可证。候选视图不含诊断、检索库及测试内容，整体未放行。',
            '私有回归补充单线程资源语义，不能由此推断并发正确性或争议场景的判据有效。') }
    return [dict(a_id=i,decision='hold',finding=x[0],next_step=x[1],g2=x[2],g4=x[3])
            for i,x in text.items()]


def results(create=False,private=False):
    files,trees,pairs=write_or_verify(create,private)
    scope=read('P5-PILOT-SCOPE.csv')
    expected=read('next/v1-candidate.2/scenarios.csv')
    relation=lambda rows:Counter((r['a_id'],r['scenario_id'],r['role']) for r in rows if r['a_id'] in IDS)
    need(len(scope)==24 and relation(scope)==relation(expected),'pilot scope')
    need(all(r['状态']=='未签认' for r in scope),'signed status changed')
    need(sum(r['role'] in ('target','compile_target') for r in scope)==7,'changed primary scope')
    classes=Counter(r['handling'] for r in files)
    need(classes=={'masked':18,'unchanged':6,'excluded':1},'file disposition')
    boundary=[]
    for i in IDS:
        counts=Counter(r['handling'] for r in files if r['a_id']==i)
        boundary.append(dict(a_id=i,old_source_files=sum(counts.values()),review_files=len(trees[i]),
                    omitted_test_file=counts['excluded'],unchanged=counts['unchanged'],masked=counts['masked'],
                    review_tree_sha256=sha(packed({f:sha(b) for f,b in trees[i].items()})),
                    diagnostic_files=0,retrieval_files=0,private_client_files=0,reference_packages=0,
                    model_release='withheld',approval='none'))
    return {'cases.csv':csv_bytes(cases()),'files.csv':csv_bytes(files),
            'boundary.csv':csv_bytes(boundary),'overlap.csv':pairs}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group()
    g.add_argument('--private',action='store_true',help='check held inputs and original evaluator clients')
    g.add_argument('--create',action='store_true',help='one time only, construct withheld reviewer inputs')
    args=p.parse_args()
    os.umask(0o077)
    for name,data in results(create=args.create,private=args.private).items():
        file=HERE/name
        if args.create:
            with file.open('xb') as stream:stream.write(data)
        need(file.read_bytes()==data,'audit output drift: '+name)
    print('4 private client pairs checked.' if args.private or args.create else 'Stored comparison receipt verified.')
    print('25 sources, 24 withheld projections, 1 test-only file removed. No model export or approval.')
