"""Second-level archive lookup by exact digest and scoped name. No extraction or execution."""
import argparse
import csv
from collections import Counter,defaultdict
import io
import json
from pathlib import Path
import re
import zipfile
import tarfile
from catalog import (EX,HERE,EV,ROOT,V4,compare,encoded,keyed,load,queue,require,sha,table)

SOURCE=ROOT/'Miragent-Recovered-All-Materials'
OUTPUT=HERE/'recovery.json'
LIMIT=256*1024**2


def inspect():
    meta=SOURCE/'inventory-and-report'
    raw=(meta/'Miragent-Recovery-Inventory-and-Audit.zip').read_bytes()
    require(sha(raw)==load(EV/'data/recovered/summary.json')['audit_sha256'],'inventory package')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        originals=list(csv.DictReader(io.StringIO(z.read('recovery/Miragent-Recovery-Archive-Index.csv').decode('utf-8-sig'))))
        history=keyed([json.loads(s) for s in z.read('historical-source/original-a120.jsonl').splitlines()],'case_id')
    tasks=keyed(V4/'tasks.csv')
    missing=keyed(EX/'bulk/q7/missing.csv')
    keys={}
    batches={}
    for i,r in missing.items():
        case=tasks[i]['case_id']
        item=history[case]
        require(item['snapshot_batch']==r['source_batch'],'batch drift')
        batches[i]=(case.casefold(),r['source_batch'].casefold())
        if i in ('A-002','A-004'):
            for k in ('technical_audit_sha256','input_binding_sha256','exact_patch_sha256'):
                keys[item[k]]=i
        if i=='A-041':
            keys[item['bounded_dedup']['previous_manifest_sha256']]=i
    require(len(keys)==7 and len(originals)==431 and len(batches)==6,'source coverage')
    names=defaultdict(set)
    matches=defaultdict(set)
    counts=Counter()
    seen=set()
    def check_name(name,archive):
        for i,pats in batches.items():
            if any(x in name.casefold() for x in pats):
                names[i].add(archive)
    def examine(name,data,archive):
        counts['inner_files']+=1
        check_name(name,archive)
        h=sha(data)
        if h in keys:matches[keys[h]].add(archive)
    def inner(data,name):
        digest=sha(data)
        if digest in seen:return
        seen.add(digest)
        try:
            if zipfile.is_zipfile(io.BytesIO(data)):
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    counts['nested_zip']+=1
                    for m in z.infolist():
                        if not m.file_size:continue
                        if m.file_size>LIMIT:
                            counts['large_inner_skipped']+=1
                            continue
                        examine(m.filename,z.read(m),digest)
            else:
                with tarfile.open(fileobj=io.BytesIO(data),mode='r:*') as t:
                    counts['nested_tar']+=1
                    for entry in t:
                        if entry.isfile() and entry.size:
                            if entry.size>LIMIT:
                                counts['large_inner_skipped']+=1
                                continue
                            examine(entry.name,t.extractfile(entry).read(),digest)
        except (zipfile.BadZipFile,tarfile.TarError,EOFError,RuntimeError,OSError):
            require(data==b'test','unexpected damaged nested archive')
            counts['unreadable_nested']+=1
    volumes=defaultdict(list)
    for item in originals:volumes[item['delivery_volume']].append(item)
    for volume,entries in sorted(volumes.items()):
        require(Path(volume).name==volume,'invalid volume')
        with zipfile.ZipFile(SOURCE/'materials'/volume) as z:
            for item in entries:
                if not item['original_name'].lower().endswith('.zip'):continue
                packed=z.read(item['delivery_member'])
                require(sha(packed)==item['sha256'],'original mismatch')
                counts['zip_originals']+=1
                with zipfile.ZipFile(io.BytesIO(packed)) as a:
                    for m in a.infolist():
                        counts['directory_entries']+=1
                        if not m.file_size or not m.filename.lower().endswith(('.zip','.crate','.tar.gz','.tgz','.tar','.tar.xz','.tar.bz2')): continue
                        counts['nested_references']+=1
                        if m.file_size>LIMIT:
                            counts['large_archive_skipped']+=1
                            continue
                        inner(a.read(m),m.filename)
    return dict(scope='named archive members one level below P5.4, nonempty files only',
                lookup_keys=len(keys),unique_nested_candidates=len(seen),counts=dict(counts),
                cases={i:dict(source_batch=missing[i]['source_batch'],digest_hit_archives=len(matches[i]),
                       id_or_batch_in_member_path=len(names[i])) for i in sorted(batches)})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    result=inspect()
    compare({OUTPUT:encoded(result)},args.create)
    print(result)
