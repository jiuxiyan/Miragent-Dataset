"""Build held, source-only reviewer copies. No macro expansion, compilation or distribution of projections."""
from core import *
import argparse, subprocess, tempfile, tarfile
from pathlib import PurePosixPath

REVIEW=MAC/'provenance/review.csv'
DEST=CONTROL/'review'
TYPES={'mod_item','function_item','trait_item','impl_item','struct_item','enum_item','use_declaration',
       'const_item','static_item','extern_crate_declaration','type_item','macro_invocation','macro_definition'}
SCOPE=re.compile(rb'^#\[(?:test|cfg\(test\))\]$')
DOCTYPE=re.compile(rb'^#!?\[doc(?:=|\((?:html_(?:root_url|logo_url|favicon_url|playground_url)|include=))')
CONDITIONAL=re.compile(rb'^#!?\[cfg_attr\([^,]+,doc(?:\([^)]*\)|=[^,]+)\)\]$')
DOC_COMMENT=re.compile(rb'(?m)^\s*//[/!]\s*(?:\x60{3,}|~{3,})')
NAMED=re.compile(r'#\s*\[\s*[\w:]+::test\b')
DOCVAL=re.compile(r'#\s*!?\s*\[\s*doc\s*=')

def lexical(tool,a,b,ranges):
    head=' '.join(f'{x} {y}' for x,y in ranges)+'\n'
    res=subprocess.run([str(tool)],input=head.encode()+a+b,capture_output=True,timeout=25)
    if res.returncode!=0:return None
    return {b'matched parsed\n':'parsed',b'matched lexical\n':'lexical'}.get(res.stdout)

def screen(c,n,b):
    from visibility import gate,marker,LICENSE,policy
    t=b.decode('utf-8')
    try:gate.review.check_visibility(c,n+'\n'+t)
    except (AssertionError,ValueError):return 'identifier'
    if any(marker(s,c) or (policy.URL.search(s) and not LICENSE.search(s.encode())) for s in t.splitlines()):
        return 'context'
    if policy.FENCE.search(t) or policy.TEST.search(t) or policy.GATE.search(t) or NAMED.search(t):return 'tests_or_examples'
    if policy.INCLUDE.search(t) or DOCVAL.search(t):return 'document_inclusion'
    if PurePosixPath(n).name in ('test.rs','tests.rs'):return 'file_scope'
    return ''

def root_syntax(c,src,buf):
    # Only the root parser is enabled. There is no crate traversal, build, plugin or macro expansion.
    from projects import tomllib
    from catalog import archives
    _,p,digest=archives(TASKS[c['a_id']])[0]
    require(sha(p.read_bytes())==digest,'old source mismatch')
    with tarfile.open(p,'r:gz') as z:
        metadata=tomllib.loads(z.extractfile(p.stem+'/Cargo.toml').read().decode())
    edition=metadata['package'].get('edition','2015')
    require(edition in ('2015','2018','2021','2024'),'bad source edition')
    rustc=Path(subprocess.check_output(['rustup','which','--toolchain','nightly','rustc'],text=True).strip())
    require(sha(rustc.read_bytes())==load(MAC/'environment.json')['binaries']['rustc'],'wrong parser')
    with tempfile.TemporaryDirectory() as d:
        for b in (src,buf):
            r=subprocess.run([str(rustc),'-Zparse-crate-root-only','--edition='+edition,'--crate-name',
                'audit_projection','--crate-type','lib','-'],input=b,cwd=d,capture_output=True,timeout=25,
                env={'PATH':'/bin:/usr/bin','HOME':d,'TMPDIR':d})
            if r.returncode or list(Path(d).iterdir()):return False
    return True

def extend(c,name,src,tool,prior):
    from visibility import PARSER,nodes,COMMENTS,LICENSE,marker,policy,tokens
    try:src.decode('utf-8')
    except UnicodeError:return None,'encoding',{}
    before=PARSER.parse(src).root_node
    blanks={}
    fence=False
    for node in nodes(before):
        k=node.type
        pos=(node.start_byte,node.end_byte)
        if k in COMMENTS:
            raw=node.text
            if LICENSE.search(raw):continue
            t=raw.decode()
            bound=bool(DOC_COMMENT.match(raw))
            # A document with an incomplete example is withheld as a whole at comment granularity.
            if prior=='unclosed_example' or fence or bound or (k=='block_comment' and ('~~~' in t or chr(96)*3 in t)):
                blanks[pos]='doc_example'
            elif (marker(t,c) or policy.URL.search(t) or policy.TEST.search(t) or policy.GATE.search(t) or
                  NAMED.search(t) or DOCVAL.search(t) or policy.INCLUDE.search(t) or
                  any(v and v.lower() in t.lower() for v in (c['case_id'],c['a_id'],c['family'],c['snapshot_batch']))):
                blanks[pos]='context'
            if bound:fence=not fence
        if k not in {'attribute_item','inner_attribute_item'}:continue
        compact=re.sub(rb'\s+',b'',node.text)
        if DOCTYPE.match(compact) or CONDITIONAL.fullmatch(compact):
            # Top-level metadata attributes only. Expressions inside macro token trees stay intact.
            if node.has_error or node.parent.type in ('token_tree','macro_rule'):return None,'ambiguous_attribute',{}
            blanks[pos]='doc_attribute'
        elif k=='attribute_item' and SCOPE.fullmatch(compact):
            # Outer attributes and doc comments precede the item they decorate.
            # Leaving them behind can accidentally attach them to the next item.
            earlier=node.prev_named_sibling
            while earlier and earlier.type in COMMENTS|{'attribute_item'}:
                if earlier.type=='attribute_item' or earlier.text.startswith((b'///',b'/**')):
                    blanks[(earlier.start_byte,earlier.end_byte)]='test'
                earlier=earlier.prev_named_sibling
            item=node
            while item is not None and item.type in COMMENTS|{'attribute_item'}:
                blanks[(item.start_byte,item.end_byte)]='test'
                item=item.next_named_sibling
            if item is None or item.type not in TYPES or item.has_error or item.parent!=node.parent:
                return None,'test_scope',{}
            blanks[(item.start_byte,item.end_byte)]='test'
    buf=bytearray(src)
    merged=[]
    tally=Counter()
    for (a,b),kind in sorted(blanks.items(),key=lambda pair:(pair[0][0],-pair[0][1])):
        if merged and b<=merged[-1][1]:continue
        if merged and a<merged[-1][1]:return None,'overlap',{}
        if LICENSE.search(src[a:b]):return None,'license_review',{}
        buf[a:b]=re.sub(rb'[^\r\n]',b' ',src[a:b])
        merged.append((a,b))
        tally[kind]+=1
    result=bytes(buf)
    if not result.strip():return None,'empty',{}
    issue=screen(c,name,result)
    if issue:return None,issue,{}
    after=PARSER.parse(result).root_node
    support=lexical(tool,src,result,merged)
    if not support:return None,'token_check',{}
    if support!='parsed':
        if not root_syntax(c,src,result):return None,'second_parser',{}
        tally['root_parser']+=1
    if before.has_error or after.has_error:
        tally['second_parser']+=1
    elif list(tokens(before,set(merged)))!=list(tokens(after,set())):return None,'token_drift',{}
    return result,'extended',tally

def gated_file(name,files,reads):
    from visibility import PARSER,nodes,COMMENTS
    from review_copies import test_only
    if test_only(name,files,reads):return True
    p=PurePosixPath(name)
    if p.name not in ('test.rs','tests.rs') or name in reads or not reads:return False
    parents=[p.parent/'mod.rs',p.parent.with_suffix('.rs') if p.parent!=PurePosixPath('src') else p.parent/'lib.rs']
    hits=0
    for parent in parents:
        path=parent.as_posix()
        if path not in reads or path not in files:continue
        root=PARSER.parse(files[path]).root_node
        if root.has_error:continue
        for node in nodes(root):
            if node.type!='mod_item' or node.child_by_field_name('name').text.decode()!=p.stem:continue
            if node.parent.type!='source_file' or node.child_by_field_name('body'):return False
            a=node.prev_named_sibling
            attrs=[]
            while a and a.type in COMMENTS|{'attribute_item'}:
                if a.type=='attribute_item':attrs.append(re.sub(rb'\s+',b'',a.text))
                a=a.prev_named_sibling
            if b'#[cfg(test)]' not in attrs or set(attrs)-{b'#[cfg(test)]',b'#[macro_use]'}:return False
            hits+=1
    return hits==1

def project(i,tool):
    from visibility import PREV,policy,SOURCES,clean
    c=SOURCES[i]
    files=dict(policy.old_files(c,PREV[i]))
    reads=[]
    for run in ['a','b']:
        rec=load(PRIVATE/'compiler-reads'/run/i/'old/result.json')
        reads.append(rec['files'] if rec['status']=='source_verified' else {})
    require(reads[0]==reads[1],'read set changed')
    keep={}
    issues=Counter()
    tally=Counter()
    details=[]
    for j,(name,src) in enumerate(sorted(files.items())):
        code,reason,_=clean(c,name,src,extended=True)
        extended=False
        if code is None and gated_file(name,files,reads[0]):
            tally['excluded']+=1
            details.append((name,sha(src),'test_only',''))
            continue
        if code is None:
            code,reason,counts=extend(c,name,src,tool,reason)
            if code is not None:
                tally.update(counts)
                extended=True
        elif src!=code and lexical(tool,code,code,[])!='parsed' and not root_syntax(c,src,code):
            code,reason,counts=extend(c,name,src,tool,'dangling_scope')
            if code is not None:
                tally.update(counts)
                extended=True
        if code is None:
            issues[reason]+=1
        else:
            require(len(code)==len(src) and all(a==b or (a not in (10,13) and b==32) for a,b in zip(src,code)),
                  'bytes or line positions changed')
            keep[name]=code
            tally['extended' if extended else 'previous']+=1
        details.append((name,sha(src),reason,sha(code) if code is not None else ''))
    require(len(keep)+tally['excluded']+sum(issues.values())==len(files),'file count mismatch')
    eligible=bool(keep) and not issues
    out=dict(a_id=i,phase=ROSTER[i]['phase'],total=len(files),retained=tally['previous'],
        additional=tally['extended'],extra_parser=tally['second_parser'],rustc_parser=tally['root_parser'],test_only=tally['excluded'],
        unresolved=sum(issues.values()),issues=' '.join(sorted(issues)),review_files=len(keep) if eligible else 0,
        review_digest=fingerprint({k:sha(v) for k,v in keep.items()}) if eligible else '',
        detail_digest=fingerprint(details),model_release='withheld',independent_review='absent')
    return out,keep if eligible else {},details

def write_or_check(i,tree,create):
    folder=DEST/i
    if not tree:
        require(not folder.exists() and not folder.is_symlink(),'partial review directory')
        return
    require(folder.resolve()==folder,'review directory changed')
    for k in tree:
        path=Path(k)
        require(not path.is_absolute() and path.parts[0]=='src' and '..' not in path.parts and path.suffix=='.rs'
                and (folder/k).resolve()==folder/k,'invalid review name')
    paths={folder/k:v for k,v in tree.items()}
    compare(paths,create)
    parent_dirs={p for f in paths for p in f.parents if folder in p.parents}
    require(set(folder.rglob('*'))==set(paths)|parent_dirs and
        all(p.stat().st_nlink==1 and p.resolve()==p for p in paths),'review contains extra files or aliases')

def gather(tool,create,select=None):
    rows=[]
    details={}
    for i in ROSTER:
        if OLD[i]['visibility']!='hold' or (select and i not in select):continue
        r,tree,entries=project(i,tool)
        print(i,r['retained'],r['additional'],r['unresolved'],r['issues'],flush=True)
        if not select:write_or_check(i,tree,create)
        rows.append(r)
        details[i]=entries
    if not select:compare({CONTROL/'view-details.json':encoded(details)},create)
    return rows

def render(rows):
    old=keyed(REVIEW,ids=IDS)
    by=keyed(rows,ids=[i for i,r in old.items() if r['method']=='hold'])
    base=load(MAC/'provenance/review.json')
    for i,r in by.items():
        val=lambda k:int(r[k])
        require(r['phase']==ROSTER[i]['phase'] and val('retained')+val('additional')+val('test_only')+val('unresolved')==
                val('total')==int(old[i]['original_files']) and bool(r['issues'])==bool(val('unresolved')) and
                bool(val('review_files'))==bool(r['review_digest']) and
                val('review_files')==(val('total')-val('test_only') if not r['issues'] else 0) and
                r['model_release']=='withheld' and r['independent_review']=='absent','invalid scope '+i)
    complete=sorted(r['a_id'] for r in rows if r['review_digest'])
    remain=sorted(set(by)-set(complete))
    stats=dict(cases=len(rows),complete=complete,remaining=remain,previous=base['complete_copies'],
       current=base['complete_copies']+len(complete),additional_files=sum(int(r['review_files']) for r in rows),
       total_files=base['complete_files']+sum(int(r['review_files']) for r in rows),
       inspected=sum(int(r['total']) for r in rows),unresolved_files=sum(int(r['unresolved']) for r in rows),
       fallback_parser_files=sum(int(r['extra_parser']) for r in rows),
       rustc_parser_files=sum(int(r['rustc_parser']) for r in rows),
       model_releases=0,eligible_for_model=0,tool_source=sha((OUT/'lexical/src/main.rs').read_bytes()),
       tool_lock=sha((OUT/'lexical/Cargo.lock').read_bytes()))
    return {'review.csv':table(rows),'review.json':encoded(stats)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path)
    p.add_argument('--inspect',nargs='+',choices=sorted(IDS))
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or (a.tool and not a.inspect),'use the lexical verifier on every held case')
    require(not a.inspect or a.tool,'need Rust verifier')
    rows=gather(a.tool.resolve(),a.create,a.inspect) if a.tool else load(OUT/'P5.43/review.csv')
    if not a.inspect:
        output(43,render(rows),a.create)
        print(load(OUT/'P5.43/review.json'))
