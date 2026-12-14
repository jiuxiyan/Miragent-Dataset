"""Screen a proposed source-only view. No model input is issued by this audit."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
from collections import defaultdict

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from review import check_visibility
from stage import PKG,require,sha,verified,rows,sums
from verify import SOURCE_SUMS


def inspect(case,content):
    flags=set()
    for name,b in content.items():
        p=PurePosixPath(name)
        require(str(p)==name and not p.is_absolute() and '..' not in p.parts and
                len(p.parts)>1 and p.parts[0]=='src' and p.suffix=='.rs'
                and all(s.lower() not in ('tests','test','examples','benches','fixtures') for s in p.parts),
                'not a source-only path')
        try:
            text=name+'\n'+b.decode('utf8')
        except UnicodeError:
            flags.add('encoding')
            continue
        try:
            check_visibility(case,text)
        except ValueError:
            flags.add('review_identifiers')
        if re.search(r'(?i)https?://|\binclude_(?:str|bytes)!',text):
            flags.add('review_external_text')
        if re.search(r'#\s*\[\s*(?:test\b|cfg\s*\(\s*test\b)',text):
            flags.add('review_inline_tests')
        if case['reference_endpoint'] and re.search(r'(?<![\d.])'+re.escape(case['reference_endpoint'])+r'(?![\d.])',text):
            flags.add('review_version_literal')
    if not content:
        flags.add('no_src_rs')
    return flags


def audit(all_cases):
    require(sha((PKG/'SHA256SUMS').read_bytes())==SOURCE_SUMS,'source table')
    index=sums()
    blocks=defaultdict(list)
    for name in index:
        if name.startswith('cases/'):
            blocks[name.split('/')[1]].append(name)
    result=[]
    for case in rows('cases.jsonl'):
        cid=case['a_id']
        if not all_cases and cid not in ('A-062','A-074'):
            continue
        prefix=case['source_tree']+'/'
        require(sha(verified(case['source_archive'],index))==case['source_sha256'],'release mismatch')
        files={}
        for key in blocks[cid]:
            if not key.startswith(prefix+'src/') or not key.endswith('.rs'):
                continue
            rel=key[len(prefix):]
            if any(s.lower() in ('tests','test','examples','benches','fixtures') for s in PurePosixPath(rel).parts):
                continue
            files[rel]=verified(key,index)
        flags=inspect(case,files)
        fingerprint=sha(json.dumps({n:sha(b) for n,b in files.items()},sort_keys=True).encode())
        result.append(dict(a_id=cid,files=len(files),source_list_sha256=fingerprint,
                           flags='|'.join(sorted(flags)),release='held_for_review'))
    require(len(result)==(120 if all_cases else 2),'intake scope')
    out=io.StringIO()
    csvout=csv.DictWriter(out,fieldnames=list(result[0]),lineterminator='\n')
    csvout.writeheader()
    csvout.writerows(result)
    return out.getvalue().encode()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--all',action='store_true')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    dst=(HERE.parent/'p4' if args.all else HERE)/'input-audit.csv'
    blob=audit(args.all)
    if args.create:
        with dst.open('xb') as f:
            f.write(blob)
    require(dst.read_bytes()==blob,'source screening drift')
    print('Source audit matched.',len(blob.splitlines())-1,'cases. No model-facing export.')
