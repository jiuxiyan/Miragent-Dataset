"""P5.3: isolate review hints in two pinned source-only projections. No model export."""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EV = HERE.parents[3]
P5 = EV/'execution/p5'
SOURCE = P5/'visibility/audit.py'
IDS = ('A-008','A-042')
PRIVATE = EV.parent.parent/'Miragent-A120-private/p53-compat/held-views'


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


require(digest(SOURCE.read_bytes())=='6a23f99a31c23f19f74058fe87258d46013220e887de3a3119e22fef762d96a0',
        'unexpected visibility scanner')
spec=importlib.util.spec_from_file_location('p5_old_screen',SOURCE)
vis=importlib.util.module_from_spec(spec)
spec.loader.exec_module(vis)
sys.path.insert(0,str(EV))
from review import check_visibility


def command_spans(code):
    """Only the test item shapes present in the two pinned old archives."""
    spans=[(l,r,'module') for l,r in vis.module_spans(code)]
    for match in vis.GATE.finditer(code):
        if any(l<=match.start()<r for l,r,_ in spans):
            continue
        extra=re.match(r'\s*(?:#\s*\[\w+\]\s*)?extern\s+crate\s+\w+\s*;',code[match.end():])
        require(extra,'unknown test-only declaration')
        spans.append((match.start(),match.end()+extra.end(),'extern'))
    for match in vis.TEST.finditer(code):
        if any(l<=match.start()<r for l,r,_ in spans):
            continue
        rest=code[match.end():]
        head=re.match(r'\s*(?:#\s*\[cfg\([^\]]+\)\]\s*)?fn\s+\w+\s*\(\)\s*\{',rest)
        require(head,'unknown standalone test')
        depth=1
        for pos in range(match.end()+head.end(),len(code)):
            depth+=(code[pos]=='{')-(code[pos]=='}')
            if depth==0:
                spans.append((match.start(),pos+1,'standalone'))
                break
        require(depth==0,'unterminated test')
    spans.sort()
    require(all(prev[1]<=cur[0] for prev,cur in zip(spans,spans[1:])),'test spans overlap')
    return spans


def replace(text,regions):
    result=list(text)
    for start,end in regions:
        require(0<=start<end<=len(text),'bad offset')
        for index in range(start,end):
            if result[index] not in '\r\n':
                result[index]=' '
    return ''.join(result)


def mask_view(source):
    # All fourteen inputs are ASCII. Fail on scope drift rather than moving byte offsets.
    text=source.decode('ascii')
    syntax=vis.mask(text)
    items=command_spans(syntax)
    cut=[(left,right) for left,right,_ in items]
    fenced=False
    examples=links=direct=phrases=pos=0
    comments=[]
    for line in text.splitlines(keepends=True):
        doc=line.lstrip().startswith(('//!','///'))
        marker=doc and vis.FENCE.match(line)
        urls=vis.URL.findall(line)
        phrase=vis.FIX.search(line) and vis.CONCERN.search(line)
        if urls or phrase or fenced or marker:
            require(line.lstrip().startswith('//') and not syntax[pos:pos+len(line)].strip(),
                    'review a non-comment occurrence')
            require(not re.search(r'licen[sc]e|copyright',line,re.I),'preserve legal notices')
        if urls:
            require(all(vis.url_kind(u)!='license_links' for u in urls),'license reference')
            direct+=sum(vis.url_kind(u)=='focused_links' for u in urls)
            links+=len(urls)
            comments.extend((pos+m.start(),pos+m.end()) for m in vis.URL.finditer(line))
        if phrase:
            phrases+=1
        if fenced or marker:
            require(doc,'unexpected doc fence')
        if phrase or fenced or marker:
            comments.append((pos,pos+len(line)))
        if marker:
            if not fenced:
                examples+=1
            fenced=not fenced
        pos+=len(line)
    require(not fenced,'unclosed example')
    view=replace(text,cut+comments)
    require(not vis.TEST.search(vis.mask(view)) and not vis.GATE.search(vis.mask(view))
            and not vis.FENCE.search(view) and not vis.URL.search(view)
            and not any(vis.FIX.search(x) and vis.CONCERN.search(x) for x in view.splitlines()),
            'remaining hint or test')
    require(len(view)==len(text) and vis.mask(view)==replace(syntax,cut),
            'production lexical content changed')
    summary=dict(urls_removed=links,focused_urls=direct,hint_lines=phrases,
                 examples_removed=examples,test_attrs=len(vis.TEST.findall(syntax)),
                 test_modules=sum(k=='module' for _,_,k in items),
                 separate_tests=sum(k=='standalone' for _,_,k in items),
                 test_imports=sum(k=='extern' for _,_,k in items))
    return view.encode('ascii'),summary


def project():
    table=vis.index(map(json.loads,(EV/'data/cases.jsonl').read_text().splitlines()))
    screening=vis.read(EV/'execution/p4/input-audit.csv')
    controls=vis.read(P5/'visibility/cases.csv')
    files={}
    records=[]
    for i in IDS:
        case=table[i]
        require(controls[i]['priority']=='hint' and controls[i]['source_list_sha256']==screening[i]['source_list_sha256'],
                'source identity')
        for number,(name,blob) in enumerate(vis.old_files(case,screening[i]),1):
            key=f'F{number:02}'
            output,summary=mask_view(blob)
            check_visibility(case,name+'\n'+output.decode('ascii'))
            files[i+'/'+key+'.txt']=output
            records.append(dict(a_id=i,file_id=key,source_sha256=digest(blob),held_view_sha256=digest(output),
                                **summary,release='held_for_review'))
    require(len(records)==14 and [sum(r[k] for r in records) for k in
            ['urls_removed','focused_urls','hint_lines','examples_removed','test_attrs',
             'test_modules','separate_tests','test_imports']]==[15,4,1,25,23,6,3,1], 'scope drift')
    return files,records


def snapshot(rows):
    buf=io.StringIO(newline='')
    wr=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    wr.writeheader()
    wr.writerows(rows)
    return buf.getvalue().encode('utf-8-sig')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true',help='write the initial counts and digests once')
    p.add_argument('--check-private',action='store_true',help='compare only against previously stored review copies')
    args=p.parse_args()
    files,rows=project()
    path=HERE/'visibility.csv'
    if args.create:
        with path.open('xb') as f:
            f.write(snapshot(rows))
    require(path.read_bytes()==snapshot(rows),'projection drift')
    if args.check_private:
        require(not PRIVATE.is_symlink() and PRIVATE.resolve()==PRIVATE and PRIVATE.is_dir(),'private location')
        for name,b in files.items():
            q=PRIVATE/name
            require(q.resolve()==q and q.read_bytes()==b,'private view drift')
    print('14 pinned files rechecked, zero releases. No programs executed.')


if __name__=='__main__':
    main()
