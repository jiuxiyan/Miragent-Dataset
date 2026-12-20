"""Supplement withheld sources only when the original test scope and documentation are verifiable."""
import argparse
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys

from catalog import EX,HERE,PRIVATE,STORE,compare,encoded,fingerprint,keyed,load,queue,require,sha,table

OUT=HERE/'provenance'
RECOVERED=PRIVATE/'supplemental-review'


def test_only(name,files,reads):
    from visibility import PARSER,nodes
    p=Path(name)
    if p.name not in ('tests.rs','test.rs') or not reads or name in reads:return False
    dirs=[p.parent/'mod.rs']
    if p.parent==Path('src'):dirs.append(Path('src/lib.rs'))
    else:dirs.append(p.parent.with_suffix('.rs'))
    verified=0
    for parent in dirs:
        doc=files.get(parent.as_posix())
        if not doc or parent.as_posix() not in reads:continue
        root=PARSER.parse(doc).root_node
        if root.has_error:continue
        for x in nodes(root):
            if x.type!='mod_item' or x.parent.type!='source_file' or x.child_by_field_name('body'):continue
            if x.child_by_field_name('name').text.decode()!=p.stem:continue
            previous=x.prev_named_sibling
            if not previous or previous.type!='attribute_item' or re.sub(rb'\s+',b'',previous.text)!=b'#[cfg(test)]':
                return False
            prior=previous.prev_named_sibling
            if prior and prior.type=='attribute_item':return False
            verified+=1
    return verified==1


def inspect(i,first,legacy,create):
    from visibility import PROJECTED,PREV,SOURCES,clean,policy
    def result(source,tree,excluded=0,issues=None):
        return dict(a_id=i,prior=first['preflight'],method=source,original_files=first['original'],
                    review_files=len(tree),excluded_test_files=excluded,blocked_by=' '.join(sorted(issues or [])),
                    digest=fingerprint({k:sha(b) for k,b in tree.items()}) if tree else '',
                    released_to_model=False,independent_review='absent')
    if i in legacy:
        # This exact directory was revalidated by P5.7, including the special test-only exception.
        d=STORE/'p57-visibility'/i
        files={p.relative_to(d).as_posix():p.read_bytes() for p in d.rglob('*.rs')}
        require(len(files)==int(legacy[i]['review_files']),'old review tree lost')
        return result('P5.7',files,int(legacy[i]['omitted_test_file']))
    if first['preflight']=='withheld_copy':
        root=PROJECTED/i
        tree={p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*.rs')}
        out=result('P5.34',tree)
        require(out['digest']==first['view_sha256'],'changed projection')
        return out
    inputs=[]
    for turn in ('a','b'):
        rec=load(PRIVATE/'compiler-reads'/turn/i/'old/result.json')
        inputs.append(rec['files'] if rec['status']=='source_verified' else {})
    require(inputs[0]==inputs[1],'inconsistent inputs')
    old=dict(policy.old_files(SOURCES[i],PREV[i]))
    eligible={}
    reasons=set()
    excluded=0
    for name,b in sorted(old.items()):
        data,reason,counts=clean(SOURCES[i],name,b,extended=True)
        if data is not None:eligible[name]=data
        elif reason=='file_scope' and test_only(name,old,inputs[0]):excluded+=1
        else:reasons.add(reason)
    d=RECOVERED/i
    if reasons:
        require(not d.exists(),'unexpected incomplete projection')
        return result('hold',{},issues=reasons)
    require(len(eligible)+excluded==len(old) and eligible,'file boundary')
    if create and not d.exists():
        for name,b in eligible.items():
            p=d/name
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(b)
    expected={d/n for n in eligible}
    dirs={q for p in expected for q in p.parents if d in q.parents}
    require(d.resolve()==d and set(d.rglob('*'))==expected|dirs and
            all(p.resolve()==p and p.stat().st_nlink==1 and
                p.read_bytes()==eligible[p.relative_to(d).as_posix()] for p in expected),'projection differs')
    return result('P5.36',eligible,excluded)


def report(rows,create=False):
    require(set(keyed(rows))==set(queue()),'review set changed')
    for r in rows:
        cleared=r['method']!='hold'
        require(str(r['released_to_model'])=='False' and r['independent_review']=='absent'
               and bool(r['digest'])==cleared and bool(r['blocked_by'])!=cleared and
               (int(r['original_files'])==int(r['review_files'])+int(r['excluded_test_files']) if cleared
                else int(r['review_files'])==0),'invalid review status')
    stats=dict(cases=len(rows),method=Counter(x['method'] for x in rows),
               complete_copies=sum(x['method']!='hold' for x in rows),
               complete_files=sum(int(x['review_files']) for x in rows),released=0)
    compare({OUT/'review.csv':table(rows),OUT/'review.json':encoded(stats)},create)
    print(stats)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--create',action='store_true')
    ap.add_argument('--private',action='store_true')
    arg=ap.parse_args()
    require(arg.private or not arg.create,'controlled inputs required')
    if arg.private:
        subprocess.run([sys.executable,'-B',str(EX/'admission/visibility/audit.py'),'--private'],check=True)
        first=keyed(OUT/'visibility.csv')
        original=keyed(EX/'admission/visibility/boundary.csv')
        data=[inspect(i,first[i],original,arg.create) for i in queue()]
    else:data=load(OUT/'review.csv')
    report(data,arg.create)
