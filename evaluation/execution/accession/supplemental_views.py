"""Check held text using explicit grammatical evidence. Keep only complete, internal reviewer copies."""
from register import *
import subprocess,tarfile
from pathlib import PurePosixPath as Posix
from intake import gate
import projections as pv
from catalog import archives
if __name__!='__main__' or any(s.split('=')[0]=='--tool'for s in sys.argv):
    import review_masks as rm
    from visibility import PARSER,COMMENTS,LICENSE,nodes,marker,policy,PREV,tokens
RESIDUAL=keyed(view(56,'remaining.csv'))
HELD={(r['a_id'],int(r['file_number'])):r for r in view(56,'files.csv')if r['outcome']=='held'}
DIAGNOSTIC='94050c4869a852871365500d0ea2ddb0111bfb86f43057f820f27d03c0c60809'

def syntax(b,tool,legacy):
    root=PARSER.parse(b).root_node
    if root.has_error:return None
    status=pv.lexical(tool,b,b,[])
    if status=='parsed':return 'syn2'
    if status!='lexical':return None
    hits=sum(v.type=='visibility_modifier'and v.text==b'crate'for v in nodes(root))
    if hits==0:return None
    p=subprocess.run([str(legacy)],input=b,capture_output=True,timeout=20)
    if p.returncode==0 and not p.stderr and p.stdout==('parsed '+str(hits)+'\n').encode():return 'syn1_visibility'
    return None

def attrs(item):
    out=[]
    k=item.prev_named_sibling
    while k and k.type in COMMENTS|{'attribute_item'}:
        if k.type=='attribute_item':out.append(k)
        k=k.prev_named_sibling
    return out

def static_routes(b,filename):
    # Permit only unescaped literal paths to other basenames. Reject generated or indirect routes.
    if re.search(rb'\binclude\s*!\s*[\[({]',b)or rm.source_redirect(b,filename):return False
    for item in re.finditer(rb'#\s*!?\s*\[\s*path\s*=',b):
        m=re.match(rb'\s*"([A-Za-z0-9_/-]+\.rs)"\s*\]',b[item.end():])
        if not m:return False
        q=m[1].decode()
        if Posix(q).is_absolute()or set(q.split('/'))&{'','..','.'}or Posix(q).name==filename:return False
    return True

def sole_test(i,n,files,read,tool,legacy):
    p=Posix(n)
    if p.name not in ('test.rs','tests.rs')or n in read or syntax(files[n],tool,legacy)!='syn2':return None
    _,path,h=archives(TASKS[i])[0]
    require(sha(original_bytes(path))==h,'wrong source')
    with tarfile.open(path,'r:gz')as pkg:
        if p.name.encode()in pkg.extractfile(path.stem+'/Cargo.toml').read():return None
        for m in pkg:
            if not m.isfile()or not m.name.endswith('.rs'):continue
            key=m.name.split('/',1)[1]
            if key.startswith('src/')and key!=n and not static_routes(pkg.extractfile(m).read(),p.name):return None
    parents=[p.parent/'mod.rs',p.parent.with_suffix('.rs') if p.parent!=Posix('src')else p.parent/'lib.rs']
    hits=[]
    for d in parents:
        q=d.as_posix()
        if q not in files:continue
        body=files[q]
        if not syntax(body,tool,legacy):return None
        for item in nodes(PARSER.parse(body).root_node):
            if item.type!='mod_item'or item.child_by_field_name('name').text.decode()!=p.stem:continue
            if item.parent.type!='source_file'or item.child_by_field_name('body'):return None
            if [rm.compact(x)for x in attrs(item)]!=[b'#[cfg(test)]']:return None
            hits.append(q)
    if len(hits)!=1:return None
    return 'test_parent_observed'if hits[0]in read else 'test_parent_static'

def documentation_pair(root):
    # Both the sole documentation generator and its only callers must be gated by cfg(doc).
    defs=[v for v in root.named_children if v.type=='macro_definition']
    if len(defs)!=1:return []
    macro=defs[0]
    mods=[v for v in root.named_children if v.type=='mod_item'and v.child_by_field_name('body')]
    if len(mods)!=1:return []
    doc=mods[0]
    if any([rm.compact(a)for a in attrs(it)]!=[b'#[cfg(doc)]']for it in (macro,doc)):return []
    rules=rm.child(macro,'macro_rule')
    if len(rules)!=1:return []
    rhs=rules[0].child_by_field_name('right')
    if not rhs or not re.fullmatch(rb'\{#\[doc=\$\w+\]pubmod\$\w+\{\}\}',rm.compact(rhs)):return []
    members=doc.child_by_field_name('body').named_children
    if not members or not all(k.type in COMMENTS|{'macro_invocation','empty_statement'}for k in members):return []
    seen=0
    for t in members:
        if t.type in COMMENTS|{'empty_statement'}:continue
        if t.child_by_field_name('macro').text!=macro.child_by_field_name('name').text:return []
        args=rm.child(t,'token_tree')
        if len(args)!=1 or not re.fullmatch(rb'\(include_str!\("[A-Za-z0-9_./-]+"\),\w+\)',rm.compact(args[0])):return []
        seen+=1
    if not seen or root.text.count(macro.child_by_field_name('name').text)!=seen+1:return []
    return [(attrs(it)[0].start_byte,it.end_byte)for it in (macro,doc)]

def pure_doc_binding(root):
    # No documentation literal. A single matcher captures a token and its output template copies it unchanged.
    if root.has_error:return False
    bindings=[]
    for r in nodes(root):
        if r.type!='macro_rule':continue
        left=r.child_by_field_name('left');right=r.child_by_field_name('right')
        if not left or not right:continue
        readers=[v for v in nodes(left)if v.type=='token_repetition_pattern'and
                re.fullmatch(rb'\$\(#\[doc=\$\w+:tt\]\)\*',rm.compact(v))]
        writers=[v for v in nodes(right)if v.type=='token_repetition'and
                re.fullmatch(rb'\$\(#\[doc=\$\w+\]\)\*',rm.compact(v))]
        if len(readers)!=1 or len(writers)!=1:continue
        args=lambda v:[x.text for x in nodes(v)if x.type=='metavariable']
        cap=args(readers[0])
        if len(cap)==1 and cap==args(writers[0])and args(r).count(cap[0])==2:
            bindings.extend([rm.interval(readers[0]),rm.interval(writers[0])])
    return len(bindings)==2 and len(list(pv.DOCVAL.finditer(root.text.decode())))==2

def harmless_literal(root):
    hits=[v for v in nodes(root)if v.type=='string_literal'and pv.NAMED.search(v.text.decode())]
    return (not root.has_error and len(hits)==1 and hits[0].parent.type=='token_tree'and
           sha(hits[0].text)==DIAGNOSTIC and len(list(pv.NAMED.finditer(root.text.decode())))==1)

def no_extra_flags(c,n,b):
    gate.review.check_visibility(c,n+'\n'+b.decode())
    issue=pv.screen(c,n,b)
    if not issue:return 'strict'
    t=b.decode()
    if Posix(n).name in ('tests.rs','test.rs')or policy.INCLUDE.search(t)or policy.FENCE.search(t)or (
       policy.TEST.search(t)or policy.GATE.search(t)):return None
    root=PARSER.parse(b).root_node
    if issue=='document_inclusion'and not pv.NAMED.search(t)and pure_doc_binding(root):return 'macro_token_binding'
    if issue=='tests_or_examples'and not pv.DOCVAL.search(t)and harmless_literal(root):return 'literal_not_test'
    return None

def ranges(root,legacy,doc_pair):
    intervals=list(doc_pair)
    for t in nodes(root):
        if t.type in COMMENTS:
            if not LICENSE.search(t.text) and (t.text.startswith((b'///',b'//!',b'/**',b'/*!')) or
                any(rx.search(t.text.decode())for rx in (policy.URL,policy.INCLUDE,pv.NAMED,pv.DOCVAL))):
                intervals.append(rm.interval(t))
        if legacy:
            macro=rm.macro_document(t)
            if macro:intervals.append(macro[0])
        if t.type not in ('attribute_item','inner_attribute_item'):continue
        compact=rm.compact(t)
        if pv.DOCTYPE.match(compact)or pv.CONDITIONAL.fullmatch(compact):
            intervals.append(rm.interval(t))
        elif t.type=='attribute_item'and pv.SCOPE.fullmatch(compact):
            item=t.next_named_sibling
            while item and item.type in COMMENTS|{'attribute_item'}:item=item.next_named_sibling
            require(item and item.type in pv.TYPES and item.parent==t.parent and not item.has_error,'unresolved scope')
            intervals.append((min(k.start_byte for k in attrs(item)),item.end_byte))
    result=[]
    for a,b in sorted(intervals,key=lambda v:(v[0],-v[1])):
        if result and b<=result[-1][1]:continue
        require(not result or a>=result[-1][1],'overlapping masks')
        result.append((a,b))
    return result

def project(c,n,b,tool,legacy):
    mode=syntax(b,tool,legacy)
    require(mode,'unsupported source grammar')
    root=PARSER.parse(b).root_node
    pair=documentation_pair(root)
    masks=ranges(root,mode=='syn1_visibility',pair)
    body=bytearray(b)
    for a,z in masks:
        require(not LICENSE.search(b[a:z]),'notice touched')
        body[a:z]=re.sub(rb'[^\n\r]',b' ',b[a:z])
    result=bytes(body)
    require(result.strip() and pv.lexical(tool,b,result,masks)and syntax(result,tool,legacy)==mode,'token or syntax change')
    reason=no_extra_flags(c,n,result)
    require(reason,'unhandled source scope')
    if mode=='syn1_visibility':reason='legacy_visibility'
    if pair:reason='documentation_only'
    return result,reason,len(masks)

def classify(i,n,tag,b):
    if not b:return 'empty_original'
    if tag=='identifier':
        hits=[]
        root=PARSER.parse(b).root_node
        for nd in nodes(root):
            if nd.type in COMMENTS and not LICENSE.search(nd.text):continue
            if nd.type in COMMENTS|{'identifier','string_literal'}and gate.review.LEAK.search(nd.text.decode()):
                hits.append('notice'if nd.type in COMMENTS and LICENSE.search(nd.text)else nd.type)
        if hits and len(set(hits))==1:
            return {'identifier':'program_name','string_literal':'program_literal','notice':'protected_notice'}.get(hits[0],'scope_check')
        return 'scope_check'
    if tag=='context':
        return 'program_url'if any(s.type=='string_literal'and policy.URL.search(s.text.decode())for s in nodes(PARSER.parse(b).root_node))else 'scope_check'
    if tag=='document_inclusion'and re.search(rb'\binclude\s*!',b):return 'code_inclusion'
    return 'macro_scope'

ELIGIBLE={'A-024','A-022','A-025','A-087','A-105'}
def inspect(tool,legacy,create):
    require(all(p.resolve()==p and p.is_file()for p in (tool,legacy)),'missing trusted parsers')
    outputs={};new=[];detail=[]
    detail_map=load(CONTROL/'view-details.json')
    prev={(x['a_id'],int(x['file_number'])):x for x in view(56,'files.csv')}
    root=DATA/'review-extensions'
    for i in RESIDUAL:
        c=rm.SOURCES[i]
        records=detail_map[i]
        files=dict(policy.old_files(c,PREV[i]))
        require(fingerprint(records)==rm.REVIEW[i]['detail_digest']and len(records)==len(files)==int(rm.REVIEW[i]['total']),
            'source scope mismatch')
        read=rm.read_index(i)
        require(all(sha(files[k])==h for k,h in read.items() if k in files),'incorrect input')
        resolved={}
        omitted=set()
        for j,(n,h,tag,old)in enumerate(records,1):
            b=files[n]
            require(sha(b)==h,'release identity')
            if (i,j)not in HELD:continue
            prior=HELD[i,j]
            require(tag==prior['prior_issue']and not old and prior['compiler_input']==('unknown'if not read else
                'read'if n in read else 'not_observed'),'incorrect issue')
            masks=0
            if i not in ELIGIBLE:
                outcome=classify(i,n,tag,b)
            elif tag=='file_scope':
                outcome=sole_test(i,n,files,read,tool,legacy)
                require(outcome,'insufficient test evidence')
                omitted.add(n)
            else:
                body,outcome,masks=project(c,n,b,tool,legacy)
                if outcome=='documentation_only':
                    macro=rm.child(PARSER.parse(b).root_node,'macro_definition')[0]
                    name=macro.child_by_field_name('name').text
                    require(not any(name in v for k,v in files.items()if k!=n),'macro referenced outside file')
                resolved[n]=body
            detail.append(dict(a_id=i,file_number=j,earlier=tag,read_status=prior['compiler_input'],
                result=outcome,retained=int(n in resolved),test_only=int(n in omitted),
                still_held=int(i not in ELIGIBLE),masked_ranges=masks,
                masked_digest=sha(resolved[n])if n in resolved else ''))
        if i not in ELIGIBLE:continue
        tree={};checks=Counter()
        for j,(n,h,tag,old)in enumerate(records,1):
            if n in omitted:continue
            if tag=='test_only':
                require(rm.pv.gated_file(n,files,read),'expired exclusion')
                omitted.add(n);continue
            b=files[n]
            if old:
                candidate=rm.reconstitute(c,n,b,old,tool)
            elif n in resolved:candidate=resolved[n]
            else:
                item=prev[i,j]
                require(item['outcome']=='syntax_verified','unknown earlier status')
                candidate,_,_=rm.mask(c,n,b,tool)
                require(candidate and sha(candidate)==item['new_digest'],'previous file drift')
            if old and i=='A-105'and pv.lexical(tool,candidate,candidate,[])!='parsed':
                require(syntax(b,tool,legacy)==syntax(candidate,tool,legacy)=='syn1_visibility','other previous syntax issue')
                candidate,k,changes=project(c,n,b,tool,legacy)
                require(k=='legacy_visibility','different syntax')
                checks['additional_legacy']+=1
                resolved[n]=candidate
            if n in resolved:
                require(no_extra_flags(c,n,candidate),'failed final screen')
                kind=syntax(candidate,tool,legacy)
                require(kind and syntax(b,tool,legacy)==kind,'inconsistent grammar')
                checks[kind]+=1
            else:
                label=rm.check_syntax(c,n,b,candidate,tool)
                checks['syn2'if label=='syn'else label]+=1
            require(len(candidate)==len(b) and all(x==y or y==32 and x not in (10,13)for x,y in zip(b,candidate))
               and len(LICENSE.findall(candidate))==len(LICENSE.findall(b)),'substantive edits or changed notice')
            require(Posix(n).parts[0]=='src'and Posix(n).suffix=='.rs'and not set(n.split('/'))&{'','.','..'},'unsafe file')
            path=root/i/n
            require(path.resolve()==path and path.is_relative_to(root/i),'indirect folder')
            tree[n]=sha(candidate)
            outputs[path]=candidate
        extra=checks.pop('additional_legacy',0)
        require(set(tree)==set(files)-omitted and tree and len(tree)==sum(checks.values()),'incorrect view')
        new.append(dict(a_id=i,files=len(tree),total=len(files),extra_legacy=extra,omitted_test=len(omitted),review_digest=fingerprint(tree),
             syn1=checks['syn1_visibility'],syn2=checks['syn2'],root_only=checks['root_only'],release='withheld'))
    compare(outputs,create)
    require(set(p for p in root.rglob('*')if p.is_symlink()or p.is_file())==set(outputs),'unexpected file in controlled review set')
    return detail,new

ACTIONS={
   'program_name':'保留原标识符，由复核人核定名称与方法隔离边界',
   'program_literal':'保留程序字面量，核对相关文本是否允许出现在受控视图',
   'protected_notice':'保留许可证和来源声明，等待可见范围的独立核定',
   'scope_check':'核查源文件上下文与判断依据',
   'program_url':'保留程序字符串中的链接，核对正常构建需要与可见范围',
   'macro_scope':'确认宏输入及输出边界或提供有依据的构建文件范围',
   'code_inclusion':'核被引用源码的实际归属、读取与可见范围',
   'empty_original':'核空文件对应的模块用途、原始构建范围和编辑边界'
}
def render(detail,new):
    current=keyed(view(56,'effective-views.csv'),ids=IDS-set(RESIDUAL))
    added=keyed(new,ids=ELIGIBLE)
    require(len(detail)==len(HELD)==32 and {(x['a_id'],int(x['file_number']))for x in detail}==set(HELD),
        'held file coverage')
    prior=keyed(OUT/'P5.43/review.csv')
    held=[];updated=[];counts=Counter()
    for d in detail:
        i=d['a_id']
        old=HELD[i,int(d['file_number'])]
        require(d['earlier']==old['prior_issue']and d['read_status']==old['compiler_input']and
            all(int(d[k])in (0,1)for k in ('retained','test_only','still_held'))and
            int(d['retained'])+int(d['test_only'])+int(d['still_held'])==1 and
            bool(int(d['retained']))==bool(re.fullmatch('[0-9a-f]{64}',d['masked_digest']))and
            bool(int(d['test_only']))==d['result'].startswith('test_parent_') and
            (i in added)==(not int(d['still_held'])) and int(d['masked_ranges'])>=0,'inconsistent disposition')
        counts[d['result']]+=1
        if int(d['still_held']):
            held.append(dict(a_id=i,file_number=d['file_number'],prior=d['earlier'],remaining=d['result'],
                old_read=d['read_status'],action=ACTIONS[d['result']]))
        else:
            require(d['result']in ('documentation_only','macro_token_binding','literal_not_test','legacy_visibility',
                  'test_parent_static','test_parent_observed'),'unknown disposition')
    for i in PLAN:
        if i in current:
            updated.append(current[i])
        elif i in added:
            d=added[i]
            require(d['release']=='withheld'and re.fullmatch('[0-9a-f]{64}',d['review_digest'])and
                int(d['total'])==int(prior[i]['total'])==int(d['omitted_test'])+int(d['files'])and
                int(d['omitted_test'])==int(prior[i]['test_only'])+sum(int(z['test_only'])for z in detail if z['a_id']==i)and
                int(d['syn1'])+int(d['syn2'])+int(d['root_only'])==int(d['files'])>0 and
                int(d['syn1'])==int(d['extra_legacy'])+sum(x['result']=='legacy_visibility'for x in detail if x['a_id']==i),
                'incomplete extension')
            updated.append(dict(a_id=i,provenance='P5.60',files=d['files'],review_digest=d['review_digest'],release='withheld'))
    scope=set(keyed(updated))
    require(IDS-scope=={x['a_id']for x in held}and not ELIGIBLE.intersection(current),'case coverage mismatch')
    result=dict(held_before=len(HELD),held_now=len(held),remaining_cases=len(IDS-scope),by_result=dict(counts),
        new_cases=list(added),complete=len(scope),also_has_entry=len(scope-set(cohort(57))),
        files_added=sum(int(d['files'])for d in new),files=sum(int(d['files'])for d in updated),
        grammar={k:sum(int(d[k])for d in new)for k in ('syn1','syn2','root_only','extra_legacy')},
        release_to_model=0,technical_additions=0,admitted=0)
    return {'results.csv':table(detail),'remaining.csv':table(held),'added.csv':table(new),'effective-views.csv':table(updated),
            'summary.json':encoded(result)}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path)
    parser.add_argument('--legacy',type=Path)
    parser.add_argument('--create',action='store_true')
    arg=parser.parse_args()
    require(bool(arg.tool)==bool(arg.legacy)and(not arg.create or arg.tool),'both parsers required')
    data=inspect(arg.tool.resolve(),arg.legacy.resolve(),arg.create) if arg.tool else(view(60,'results.csv'),view(60,'added.csv'))
    save(60,render(*data),arg.create)
    print(view(60,'summary.json'))
