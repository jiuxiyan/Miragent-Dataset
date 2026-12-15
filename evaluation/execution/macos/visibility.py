"""Withheld source-only review copies. Do not distribute or compile these projections."""
import argparse
from collections import Counter
from importlib.metadata import version
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import re
from tree_sitter import Language,Parser
import tree_sitter_rust

from catalog import (EX,HERE,PRIVATE,compare,encoded,fingerprint,keyed,load,queue,require,sha,table)
from intake import gate

src=spec_from_file_location('p5mask',EX/'p5/visibility/audit.py')
policy=module_from_spec(src)
src.loader.exec_module(policy)
PARSER=Parser(Language(tree_sitter_rust.language()))
PROJECTED=PRIVATE/'withheld'
COMMENTS={'line_comment','block_comment'}
TEST=re.compile(rb'^#\[(?:test|cfg\(test\))\]$')
LICENSE=re.compile(rb'(?i)copyright|licen[cs]e|SPDX-')
FENCE=re.compile(rb'^\s*//[/!]\s*(?:\x60{3}|~{3})')
SOURCES=keyed(gate.review.rows('cases.jsonl'))
PREV=keyed(EX/'next/remaining/visibility.csv')


def nodes(root):
    todo=[root]
    while todo:
        n=todo.pop()
        yield n
        if n.type not in COMMENTS:todo.extend(reversed(n.named_children))


def tokens(root,omit):
    todo=[root]
    while todo:
        n=todo.pop()
        if n.type in COMMENTS or (n.start_byte,n.end_byte) in omit:continue
        if n.child_count:todo.extend(reversed(n.children))
        else:yield n.type,n.text


def marker(t,c):
    return (policy.ADVISORY.search(t) or gate.review.LEAK.search(t) or
            policy.literal(t,c['reference_endpoint']) or
            any(h[:7] in t for h in c['fix_commits']) or
            (policy.FIX.search(t) and policy.CONCERN.search(t)))


def clean(c,name,b,extended=False):
    old=PARSER.parse(b).root_node
    if old.has_error:return None,'parser',Counter()
    edits={}
    fence=False
    for node in nodes(old):
        span=(node.start_byte,node.end_byte)
        if node.type=='attribute_item' and TEST.fullmatch(re.sub(rb'\s+',b'',node.text)):
            target=node
            while target and target.type in COMMENTS|{'attribute_item'}:
                edits[(target.start_byte,target.end_byte)]='test'
                target=target.next_named_sibling
            if not target or target.type not in {'mod_item','function_item','impl_item','use_declaration',
                    'const_item','struct_item','enum_item','type_item','macro_invocation','extern_crate_declaration'}:
                return None,'test_scope',Counter()
            edits[(target.start_byte,target.end_byte)]='test'
        elif node.type=='inner_attribute_item' and re.fullmatch(
                rb'#!\[doc\(html_root_url\s*=\s*"https?://[^"\r\n]+"\)\]',node.text):
            edits[span]='doc_attribute'
        elif extended and node.type in ('inner_attribute_item','attribute_item') and (
                re.fullmatch(rb'#\s*!?\s*\[\s*doc\s*=\s*include_str!\s*\([^;]*\)\s*\]',node.text,re.S)
                or re.fullmatch(rb'#\s*!?\s*\[\s*doc\s*\(\s*html_root_url\s*=\s*[^;\n]*\)\s*\]',node.text)
                or (re.fullmatch(rb'#\s*!?\s*\[\s*doc\s*=\s*"(?:[^"\\]|\\.)*"\s*\]',node.text,re.S)
                    and (policy.URL.search(node.text.decode()) or marker(node.text.decode(),c)))):
            edits[span]='doc_attribute'
        elif node.type in COMMENTS:
            raw=node.text
            text=raw.decode('utf-8')
            boundary=bool(FENCE.match(raw))
            if not LICENSE.search(raw):
                if fence or boundary or (node.type=='block_comment' and policy.FENCE.search(text)):
                    edits[span]='example'
                elif policy.URL.search(text) or marker(text,c):
                    edits[span]='link_or_marker'
            if boundary:fence=not fence
    if fence:return None,'unclosed_example',Counter()
    out=bytearray(b)
    counts=Counter()
    limit=0
    for (a,z),kind in sorted(edits.items(),key=lambda kv:(kv[0][0],-kv[0][1])):
        if z<=limit:continue
        if a<limit:return None,'overlap',Counter()
        if LICENSE.search(b[a:z]):return None,'license_review',Counter()
        out[a:z]=re.sub(rb'[^\r\n]',b' ',b[a:z])
        counts[kind]+=1
        limit=z
    buf=bytes(out)
    if not buf.strip():return None,'file_scope',counts
    require(len(b)==len(buf) and all(x==y or (y==32 and x not in (10,13)) for x,y in zip(b,buf)),
            'mask changed a line or inserted text')
    doc=PARSER.parse(buf).root_node
    if doc.has_error or list(tokens(old,set(edits)))!=list(tokens(doc,set())):return None,'syntax_or_token_drift',counts
    text=buf.decode('utf-8')
    try:gate.review.check_visibility(c,name+'\n'+text)
    except (ValueError,AssertionError):return None,'identifier',counts
    if (any(marker(s,c) for s in text.splitlines()) or policy.FENCE.search(text)
        or any(policy.URL.search(s) and not LICENSE.search(s.encode()) for s in text.splitlines())):
        return None,'context',counts
    if policy.TEST.search(text) or policy.GATE.search(text) or re.search(r'#\s*\[\s*[\w:]+::test\b',text):
        return None,'test_scope',counts
    check_text=text
    if extended:
        # Allow only literal in-source documentation without expressions or external text.
        check_text=re.sub(r'#\s*!?\s*\[\s*doc\s*=\s*"(?:[^"\\]|\\.)*"\s*\]','',text)
    if policy.INCLUDE.search(text) or re.search(r'#\s*!?\s*\[\s*doc\s*=',check_text):
        return None,'document_inclusion',counts
    if Path(name).name in ('test.rs','tests.rs'):return None,'file_scope',counts
    return buf,'verified',counts


def verify(i,create=False):
    spec=SOURCES[i]
    original=policy.old_files(spec,PREV[i])
    checks=Counter()
    reasons=Counter()
    marked={}
    for n,b in original:
        dst,label,count=clean(spec,n,b)
        reasons[label]+=1
        checks.update(count)
        if dst is not None:marked[n]=dst
    folder=PROJECTED/i
    ok=len(marked)==len(original)
    if ok:
        if create and not folder.exists():
            for name,data in marked.items():
                f=folder/name
                f.parent.mkdir(parents=True,exist_ok=True)
                with f.open('xb') as stream:stream.write(data)
        require(folder.resolve()==folder and folder.is_dir(),'missing withheld copy')
        paths=set(folder.rglob('*'))
        files={folder/n for n in marked}
        dirs={q for p in files for q in p.parents if folder in q.parents}
        require(paths==files|dirs and all(not p.is_symlink() for p in paths),'unexpected projected material')
        for n,data in marked.items():
            f=folder/n
            require(f.is_file() and f.stat().st_nlink==1 and f.read_bytes()==data,'projection changed')
    else:require(not folder.exists(),'partial review directory')
    return dict(a_id=i,original=len(original),static_checks_passed=len(marked),not_cleared=len(original)-len(marked),
                review_files=len(marked) if ok else 0,view_sha256=fingerprint({k:sha(v) for k,v in marked.items()}) if ok else '',
                preflight='withheld_copy' if ok else 'manual_scope_needed',held_for=' '.join(sorted(set(reasons)-{'verified'})),
                doc_attributes=checks['doc_attribute'],test_regions=checks['test'],example_comments=checks['example'],context_comments=checks['link_or_marker'],
                diagnostics=0,external_retrieval=0,model_release='withheld')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--create',action='store_true')
    ap.add_argument('--case',choices=sorted(queue()))
    arg=ap.parse_args()
    require(version('tree-sitter')==version('tree-sitter-rust')=='0.23.2','parser changed')
    if arg.case:print(verify(arg.case,arg.create))
    else:
        rows=[verify(i,arg.create) for i in queue()]
        total=dict(cases=len(rows),static_checks_passed=sum(r['static_checks_passed'] for r in rows),
                   original_files=sum(r['original'] for r in rows),withheld_files=sum(r['review_files'] for r in rows),
                   released=0,status=Counter(r['preflight'] for r in rows))
        compare({HERE/'provenance/visibility.csv':table(rows),HERE/'provenance/visibility.json':encoded(total)},arg.create)
        print(total)
