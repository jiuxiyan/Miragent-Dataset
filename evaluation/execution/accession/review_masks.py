"""Conservative offline extensions for source-only reviewer projections. Never expand macros or release views."""
from register import *
from intake import gate
from pathlib import PurePosixPath as Pure
import projections as pv
# The historical verifier has no parser dependency in public mode.
if __name__!='__main__' or '--tool'in sys.argv or any(v.startswith('--tool=') for v in sys.argv):
    from visibility import PARSER,COMMENTS,SOURCES,PREV,LICENSE,policy,nodes,clean

HOLD=keyed(PRIOR/'visibility-hold.csv')
REVIEW=keyed(OUT/'P5.43/review.csv')
GATE=re.compile(rb'^#\[cfg\(test\)\]$')
TOKIO=re.compile(rb'^#\[tokio::test(?:\(.*\))?\]$')
DOC=re.compile(rb'^#?!?\[doc=')
def compact(v):return re.sub(rb'\s+',b'',v.text)
def child(v,k):return [n for n in v.named_children if n.type==k]
def interval(n):return n.start_byte,n.end_byte
def test_gate(raw):
    return bool(GATE.fullmatch(raw)or re.fullmatch(rb'#\[cfg\(all\(test,not\([a-zA-Z_][\w]*\)\)\)\]',raw))

def att(v):
    attr=child(v,'attribute')
    if len(attr)!=1:return None
    t=child(attr[0],'token_tree')
    if len(t)!=1 or not t[0].text.startswith(b'('):return None
    return t[0]
def group_args(t):
    fields=[[]]
    for node in t.children[1:-1]:
        if node.type==',':fields.append([])
        else:fields[-1].append(node)
    if fields and not fields[-1]:fields.pop()
    return fields

def metadata(v):
    if v.type not in ('inner_attribute_item','attribute_item')or v.has_error:return None
    raw=compact(v)
    x=att(v)
    if x is None:return None
    parts=group_args(x)
    if raw.startswith((b'#[cfg_attr(',b'#![cfg_attr('))and len(parts)>1 and parts[0]and all(
        len(q)>=3 and q[0].text==b'doc'and q[1].type=='='for q in parts[1:]):
        return interval(v),'cfg_docs'
    if (raw.startswith(b'#[deprecated(') and len(parts)==1 and len(parts[0])==3 and
          [t.type for t in parts[0]]==['identifier','=','string_literal'] and parts[0][0].text==b'note'
          and policy.URL.search(parts[0][-1].text.decode())):
        # Keep the deprecation attribute. Omit only its single documentary argument list.
        return interval(x),'deprecation_note'
    if raw.startswith(b'#[expect(')and len(parts)==2 and len(parts[0])==1 and parts[0][0].text==b'missing_docs'and (
         len(parts[1])==3 and parts[1][0].text==b'reason' and parts[1][1].type=='='and
         parts[1][2].type=='string_literal'and policy.INCLUDE.search(parts[1][2].text.decode())):
        comma=parts[1][0].prev_sibling
        if comma and comma.type==',':return (comma.start_byte,parts[1][2].end_byte),'lint_reason'
    return None

def macro_document(v):
    if v.type!='token_tree'or v.has_error or not v.text.startswith(b'[')or not DOC.match(compact(v)):return None
    prev=v.prev_sibling
    if not prev or prev.type!='#' or v.parent.type not in ('token_repetition','token_tree'):return None
    # Only the output branch of a declarative macro, never a token pattern or input invocation.
    p=v.parent
    while p and p.type in ('token_tree','token_repetition'):p=p.parent
    if not p or p.type!='macro_rule'or p.has_error:return None
    key=p.child_by_field_name('right')
    if not key or key.start_byte>prev.start_byte or key.end_byte<v.end_byte:return None
    if v.parent.type=='token_repetition'and v.next_named_sibling is None:
        symbols=[k.type for k in v.parent.children]
        if symbols in (['$','(','#','token_tree',')','*'],['$','(','#','token_tree',')','+']):
            return interval(v.parent),'repeated_docs'
        return None
    return (prev.start_byte,v.end_byte),'transcriber_docs'

def guarded(v):
    if v.type!='attribute_item'or v.has_error:return None
    raw=compact(v)
    explicit=GATE.fullmatch(raw)
    if not explicit and not TOKIO.fullmatch(raw):return None
    container=v.parent
    start=v.start_byte
    older=v.prev_named_sibling
    while older and older.type in COMMENTS|{'attribute_item'}:
        if older.type=='attribute_item'or older.text.startswith((b'///',b'/**')):start=older.start_byte
        older=older.prev_named_sibling
    item=v.next_named_sibling
    while item and item.type in COMMENTS|{'attribute_item'}:item=item.next_named_sibling
    if not item or item.has_error:return None
    if explicit and container.type=='field_initializer'and item.type=='field_identifier':
        if container.has_error or container.parent.type!='field_initializer_list':return None
        start=container.start_byte;item=container
    if explicit and item.type in ('field_declaration','field_initializer')and (
            item.parent.type in ('field_declaration_list','field_initializer_list')):
        following=item.next_sibling
        if not following or following.type not in (',','}'):return None
        return (start,following.end_byte if following.type==','else item.end_byte),'test_field'
    if explicit and item.type in ('expression_statement','let_declaration')and container.type in ('block','source_file'):
        if container.type=='source_file'and not child(item,'macro_invocation'):return None
        return (start,item.end_byte),'test_statement'
    if not explicit and item.type=='function_item':return (start,item.end_byte),'async_test'
    return None

def macro_test(v):
    # Accept simple whole attributes in a transcriber with a bounded, balanced item after them.
    if v.type!='token_tree' or v.has_error or v.text not in (b'[cfg(test)]',b'[test]'):return None
    prior=v.prev_sibling
    if not prior or prior.type!='#':return None
    p=v.parent
    while p and p.type in ('token_tree','token_repetition'):p=p.parent
    if not p or p.type!='macro_rule'or p.has_error:return None
    rhs=p.child_by_field_name('right')
    if not rhs or rhs.start_byte>prior.start_byte or rhs.end_byte<v.end_byte:return None
    if prior.prev_sibling and prior.prev_sibling.type=='token_tree'and prior.prev_sibling.text.startswith(b'['):return None
    siblings=[]
    t=v.next_sibling
    while t and len(siblings)<32:
        if t.type in COMMENTS or t.has_error:return None
        siblings.append(t)
        if t.text==b';'or t.type=='token_tree' and t.text.startswith(b'{'):break
        t=t.next_sibling
    kinds=tuple(t.type for t in siblings)
    if not kinds:return None
    if v.text==b'[test]':
        if kinds not in (('fn','identifier','token_tree','token_tree'),('fn','metavariable','token_tree','token_tree')):return None
        if siblings[2].text!=b'()'or not siblings[3].text.startswith(b'{'):return None
    elif kinds==('mod','identifier','token_tree'):
        if not siblings[-1].text.startswith(b'{'):return None
    elif kinds[0]=='impl':
        if not siblings[-1].text.startswith(b'{')or kinds.count('for')!=1 or kinds.count('token_tree')!=1:return None
        if any(k not in {'impl','identifier','for','<','>','metavariable','const','primitive_type',':',',','where','token_tree'} for k in kinds):return None
    elif kinds[0]=='const'and kinds[-1]==';':
        if kinds.count('=')!=1 or 'identifier' not in kinds or not all(t.text.startswith(b'[')for t in siblings if t.type=='token_tree'):return None
    else:return None
    return (prior.start_byte,siblings[-1].end_byte),'macro_test'

def verified_mod(v,src,tool):
    if v.type!='attribute_item'or compact(v)!=b'#[cfg(test)]'or v.parent.type!='source_file':return None
    item=v.next_named_sibling
    if not item or item.type!='mod_item' or not item.has_error:return None
    if v.prev_named_sibling and v.prev_named_sibling.type=='attribute_item':return None
    body=item.child_by_field_name('body')
    if body is None or body.type!='declaration_list' or not body.text.startswith(b'{')or not body.text.endswith(b'}'):return None
    unit=src[v.start_byte:item.end_byte]
    if pv.lexical(tool,unit,unit,[])!='parsed':return None
    return (v.start_byte,item.end_byte),'standalone_test_module'

def mask(c,n,src,tool):
    root=PARSER.parse(src).root_node
    decisions=[]
    for node in nodes(root):
        found=metadata(node) or macro_document(node) or guarded(node) or macro_test(node) or verified_mod(node,src,tool)
        if found:decisions.append(found)
    merged=[];count=Counter();buf=bytearray(src)
    for (a,b),reason in sorted(decisions,key=lambda x:(x[0][0],-x[0][1])):
        if merged and b<=merged[-1][1]:continue
        if merged and a<merged[-1][1]:return None,'ambiguous_overlay',{}
        if LICENSE.search(src[a:b]):return None,'license_held',{}
        buf[a:b]=re.sub(rb'[^\n\r]',b' ',src[a:b])
        merged.append((a,b));count[reason]+=1
    if not merged:return None,'no_safe_extension',{}
    after=bytes(buf)
    if not after.strip():return None,'empty',{}
    verdict=pv.lexical(tool,src,after,merged)
    if verdict!='parsed' and not (verdict=='lexical'and pv.root_syntax(c,src,after)):return None,'first_parser',{}
    revised,reason,_=pv.extend(c,n,after,tool,'additional_review')
    if not revised:return None,reason,{}
    if pv.screen(c,n,revised):return None,'remaining_identifier',{}
    if pv.lexical(tool,revised,revised,[])!='parsed'and not pv.root_syntax(c,src,revised):return None,'final_parser',{}
    require(len(revised)==len(src)and all(b==a or b==32 and a not in (10,13)for a,b in zip(src,revised)),
         'substantive edits are not allowed')
    return revised,'withheld',dict(count)

def attribute_gate(node):
    if node.type!='attribute_item' or node.has_error:return False
    b=compact(node)
    return test_gate(b)or bool(re.fullmatch(rb'#\[cfg\(all\(test,not\(target_arch="[A-Za-z0-9_]+"\)\)\)\]',b)and b.count(b'"')==2)

def source_redirect(data,name):
    if name.encode() not in data:return False
    tree=PARSER.parse(data).root_node
    for match in re.finditer(re.escape(name.encode()),data):
        token=tree.descendant_for_byte_range(match.start(),match.end())
        while token and token.type not in COMMENTS:token=token.parent
        if not token or token.has_error:return True
    return False

def test_source(i,name,files,read,tool):
    """Static test-only module classification. A missing read set never counts as proof of exclusion."""
    from catalog import archives
    import tarfile
    p=Pure(name)
    if p.name not in ('test.rs','tests.rs'):return None
    raw=files[name]
    if not raw or pv.lexical(tool,raw,raw,[])!='parsed':return None
    node=PARSER.parse(raw).root_node
    if node.has_error:return None
    # A guard on the entire file governs every item, even if the compiler opened its source.
    inner=False
    for child_ in node.named_children:
        if child_.type in COMMENTS:continue
        if child_.type!='inner_attribute_item':break
        if compact(child_)==b'#![cfg(test)]':inner=True
    _,z,digest=archives(TASKS[i])[0]
    require(sha(original_bytes(z))==digest,'release changed')
    with tarfile.open(z,'r:gz') as pkg:
        manifest=pkg.extractfile(z.stem+'/Cargo.toml').read()
        if name.encode() in manifest or p.name.encode() in manifest:return None
        for member in pkg:
            if not member.isfile()or not member.name.endswith('.rs'):continue
            n=member.name.split('/',1)[1]
            if not n.startswith('src/')or n==name:continue
            b=pkg.extractfile(member).read()
            if source_redirect(b,p.name) or re.search(rb'\binclude\s*!\s*[\[({]|#\s*!?\s*\[\s*path\s*=',b):return None
    if inner:return 'whole_file_test_gate'
    if name in read:return None
    candidates=[p.parent/'mod.rs',p.parent.with_suffix('.rs')if p.parent!=Pure('src')else p.parent/'lib.rs']
    matches=[]
    for path in candidates:
        origin=path.as_posix()
        if origin not in files:continue
        data=files[origin]
        tree=PARSER.parse(data).root_node
        if tree.has_error or pv.lexical(tool,data,data,[])!='parsed':return None
        for item in nodes(tree):
            if item.type!='mod_item'or item.child_by_field_name('name').text.decode()!=p.stem:continue
            if item.parent.type!='source_file'or item.child_by_field_name('body'):return None
            k=item.prev_named_sibling
            attrs=[]
            while k and k.type in COMMENTS|{'attribute_item'}:
                if k.type=='attribute_item':attrs.append(k)
                k=k.prev_named_sibling
            if len(attrs)!=1 or not attribute_gate(attrs[0]):return None
            matches.append(origin)
    if len(matches)!=1:return None
    return 'parent_test_gate_read' if matches[0]in read else 'parent_test_gate_static'

def read_index(i):
    published=[v for v in load(MAC/'provenance/compiler.csv')if v['a_id']==i and v['side']=='old']
    ref,=published
    pair=[]
    for turn in ('a','b'):
        f=PRIVATE/'compiler-reads'/turn/i/'old/result.json'
        require(f.resolve()==f,'redirected trace')
        r=load(f)
        require(fingerprint(r)==ref['receipt_'+turn] and r['a_id']==i and r['status']==ref['status']
                and r['package']==TASKS[i]['source_sha256'],'wrong compiler receipt')
        pair.append(r['files']if r['status']=='source_verified'else {})
    require(pair[0]==pair[1],'different read sets')
    return pair[0]

def reconstitute(c,n,raw,expected,tool):
    code,reason,_=clean(c,n,raw,extended=True)
    if code is None or sha(code)!=expected:
        code,reason,_=pv.extend(c,n,raw,tool,reason if code is None else 'dangling_scope')
    require(code and sha(code)==expected,'previous partial projection not reproducible')
    return code

def check_syntax(c,n,src,b,tool):
    require(len(src)==len(b) and b.strip() and all(y==x or y==32 and x not in (10,13)
               for x,y in zip(src,b)),'more than whitespace masking')
    require(Pure(n).parts[0]=='src' and Pure(n).suffix=='.rs' and '..'not in Pure(n).parts,'unsafe source name')
    gate.review.check_visibility(c,n+'\n'+b.decode())
    if pv.lexical(tool,b,b,[])=='parsed':return 'syn'
    require(pv.root_syntax(c,src,b),'unverified syntax')
    return 'root_only'

def extend_held(i,records,tool,materialize):
    meta=REVIEW[i]
    c=SOURCES[i]
    files=dict(policy.old_files(c,PREV[i]))
    require(fingerprint(records)==meta['detail_digest'] and len(records)==int(meta['total'])==len(files),
            'wrong baseline projection inventory')
    read=read_index(i)
    results=[]
    resolved={}
    pending=[]
    skip=set()
    for j,(n,h,issue,existing)in enumerate(records,1):
        require(sha(files[n])==h,'incorrect source')
        if existing:continue
        if issue=='test_only':
            require(pv.gated_file(n,files,read),'unconfirmed prior exemption')
            skip.add(n);continue
        raw=files[n]
        excluded=test_source(i,n,files,read,tool)
        changes={}
        if excluded:
            result=excluded
            skip.add(n)
        else:
            changed,why,changes=mask(c,n,raw,tool)
            if changed is not None:
                resolved[n]=changed
                result='syntax_verified'
            else:
                pending.append(n)
                result='held'
        results.append(dict(a_id=i,file_number=j,prior_issue=issue,outcome=result,
            compiler_input='unknown'if not read else 'read'if n in read else 'not_observed',
            protections=len(LICENSE.findall(raw)),masked=sum(changes.values()),
            categories=' '.join(sorted(changes)),new_digest=sha(resolved[n])if n in resolved else ''))
    require(len(results)==int(meta['unresolved']),'wrong residual file count')
    full={}
    checks=Counter()
    if not pending and materialize:
        for n,h,issue,existing in records:
            if n in skip:continue
            raw=files[n]
            b=resolved[n] if n in resolved else reconstitute(c,n,raw,existing,tool)
            checks[check_syntax(c,n,raw,b,tool)]+=1
            full[n]=b
        require(full and set(full)==set(files)-skip,'unjustified omission')
    status=dict(a_id=i,checked=len(results),new_masked=len(resolved),test_only=sum(v['outcome'].startswith(('parent_','whole_')) for v in results),
                still_held=len(pending),full_view_files=len(full),syn=checks['syn'],root_only=checks['root_only'],
                view_digest=fingerprint({n:sha(b)for n,b in full.items()})if full else '',
                release='withheld',technical_credit=0)
    return status,results,full

def material(tool,create):
    require(tool.is_file()and tool.resolve()==tool,'use an explicit trusted syntax tool')
    details=load(CONTROL/'view-details.json')
    require(set(HOLD)==set(cohort(56))|{'A-097'}and set(HOLD)<=set(details),'incorrect holds')
    records=[];audit=[];inventory={}
    root=DATA/'review'
    for i in HOLD:
        summary,items,tree=extend_held(i,details[i],tool,True)
        records.append(summary)
        audit.extend(items)
        if tree:
            for n,b in tree.items():
                p=root/i/n
                require(p.resolve()==p and p.is_relative_to(root/i),'indirect reviewer path')
                inventory[p]=b
    compare(inventory,create)
    require(set(f for f in root.rglob('*') if f.is_file()or f.is_symlink())==set(inventory),'unknown files in review set')
    return records,audit

def render(records,audit):
    old=keyed(OUT/'P5.43/effective-views.csv')
    items=keyed(records,ids=HOLD)
    require(len(audit)==70 and len({(r['a_id'],int(r['file_number']))for r in audit})==70 and
          {r['a_id']for r in audit}==set(HOLD) and not set(old).intersection(HOLD),'miscounted file issues')
    complete={};remaining=[]
    for i in HOLD:
        v=items[i]
        source=REVIEW[i]
        part=[r for r in audit if r['a_id']==i]
        categories=Counter(r['outcome']for r in part)
        n=lambda k:int(v[k])
        require(set(categories)<={'held','syntax_verified','parent_test_gate_read','parent_test_gate_static','whole_file_test_gate'}and
           len(part)==n('checked')==int(HOLD[i]['files'])==n('new_masked')+n('test_only')+n('still_held') and
           categories['syntax_verified']==n('new_masked') and categories['held']==n('still_held')and
           n('full_view_files')==n('syn')+n('root_only') and v['release']=='withheld' and not int(v['technical_credit'])
           and bool(v['view_digest'])==bool(n('full_view_files'))==(not n('still_held')),'view counts')
        observed=Counter(r['compiler_input']for r in part)
        require(all(observed[k]==int(HOLD[i][l])for k,l in [('read','old_read'),('not_observed','old_unobserved'),('unknown','old_unknown')]),
                'read provenance drift')
        for r in part:
            require(1<=int(r['file_number'])<=int(source['total'])and r['prior_issue']in source['issues'].split()and
                (r['outcome']=='syntax_verified')==bool(r['new_digest'])==bool(int(r['masked']))==bool(r['categories']),
                'inconsistent reviewer outcome')
        if not n('still_held'):
            require(n('full_view_files')==int(source['total'])-int(source['test_only'])-n('test_only'),
                    'wrong number of retained files')
            complete[i]=v
        else:
            remaining.append(dict(a_id=i,remaining=n('still_held'),issues=' '.join(sorted({
                     r['prior_issue']for r in part if r['outcome']=='held'})),prior_action=HOLD[i]['next_action']))
    effective=[]
    for i in PLAN:
        if i in old:
            v=old[i]
            effective.append(dict(a_id=i,provenance='P5.43',files=int(v['review_files']),review_digest=v['current_digest'],release='withheld'))
        if i in complete:
            v=complete[i]
            effective.append(dict(a_id=i,provenance='P5.56',files=int(v['full_view_files']),review_digest=v['view_digest'],release='withheld'))
    require(set(keyed(effective)).isdisjoint(keyed(remaining)) and set(keyed(effective))|set(keyed(remaining))==IDS,
            'unbalanced reviewer roster')
    summary=dict(prior_complete=len(old),completed_here=list(complete),current_complete=len(effective),
        prior_issue_files=len(audit),file_outcomes=dict(Counter(r['outcome']for r in audit)),
        still_held=len(remaining),unresolved_files=sum(int(x['remaining'])for x in remaining),
        extra_views_files=sum(int(d['full_view_files'])for d in records),review_files=sum(d['files']for d in effective),
        changed_incomplete_only=sum(int(d['new_masked'])for d in records if int(d['still_held'])),
        model_release=0,new_technical=0,newly_admitted=0)
    return {'screen.csv':table(records),'files.csv':table(audit),'remaining.csv':table(remaining),
           'effective-views.csv':table(effective),'screen.json':encoded(summary)}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool',type=Path)
    parser.add_argument('--create',action='store_true')
    arg=parser.parse_args()
    require(not arg.create or arg.tool,'creation requires full parser checks')
    vals=material(arg.tool.resolve(),arg.create)if arg.tool else(view(56,'screen.csv'),view(56,'files.csv'))
    save(56,render(*vals),arg.create)
    print(view(56,'screen.json'))
