"""Recheck unassigned material in place. Return only catalog evidence, never assign a task from a name."""
from core import *
import argparse,csv,io,hashlib,json,zipfile
from pathlib import PurePosixPath
from receipts import classify

MATERIAL=EX.parent.parent/'Miragent-Recovered-All-Materials'
AUDIT=MATERIAL/'inventory-and-report'
LOCKS=CONTROL/'metadata'
ARCHIVE_SHA='24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a'

def hashfile(p):
    require(p.is_file() and p==p.resolve(),'missing or indirect file')
    h=hashlib.sha256()
    with p.open('rb') as st:
        for block in iter(lambda:st.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def contents():
    full=AUDIT/'Miragent-Recovery-Inventory.csv'
    catalog=AUDIT/'Miragent-Recovery-Archive-Index.csv'
    expected=load(EX.parent/'data/recovered/summary.json')
    require(hashfile(full)==expected['inventory_sha256'] and hashfile(catalog)==ARCHIVE_SHA,'recovery catalog mismatch')
    index=keyed(catalog,'artifact_id')
    volumes=keyed(EX.parent/'data/recovered/volumes.csv','name')
    require(len(volumes)==19 and len(index)==431,'source set')
    state=Counter()
    raw=defaultdict(dict)
    with full.open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            state[r['recovery_status']]+=1
            if r['recovery_status']!='recovered_unbound_member':continue
            a=r['artifact_id']
            v,art,n=r['recovered_path'].split('::')
            require(not r['case_id'] and r['catalog_id']=='未记录' and r['binding_method']=='unbound' and n.rsplit('/',1)[-1]==r['file_name'] and
                    v==index[a]['delivery_volume'] and art==index[a]['delivery_member'] and v in volumes,'misrouted member')
            size=int(r['file_size'])
            require(n not in raw[a] and PurePosixPath(n).as_posix()==n and not n.startswith('/')
                and '..' not in n.split('/') and re.fullmatch('[a-f0-9]{64}',r['sha256']) and
                0<=size<=64*1024**2,'ambiguous archive member')
            raw[a][n]=(r['sha256'],size)
    require(state==expected['inventory_status'] and sum(map(len,raw.values()))==state['recovered_unbound_member'],'inventory tally')
    return raw,index,volumes

def earlier():
    audit=AUDIT/'Miragent-Recovery-Inventory-and-Audit.zip'
    require(hashfile(audit)==load(EX.parent/'data/recovered/summary.json')['audit_sha256'],'audit checksum mismatch')
    with zipfile.ZipFile(audit) as z:
        desc=keyed([json.loads(r) for r in z.read('historical-source/original-a120.jsonl').splitlines()],'case_id')
    keys={}
    for i in members(47):
        d=desc[TASKS[i]['case_id']]
        require(d['snapshot_batch']==ROSTER[i]['source_batch'],'historical batch mismatch')
        if i in ('A-002','A-004'):
            for k in ('technical_audit_sha256','input_binding_sha256','exact_patch_sha256'):keys[d[k]]=i
        if i=='A-041':keys[d['bounded_dedup']['previous_manifest_sha256']]=i
    require(len(keys)==7,'missing search anchor')
    return keys

def data_for(h):
    p=LOCKS/h
    require(re.fullmatch('[0-9a-f]{64}',h) and p.is_file() and p.resolve()==p,'unexpected metadata locator')
    data=p.read_bytes()
    require(sha(data)==h,'changed metadata')
    return data

def material_scan(store):
    raw,index,volumes=contents()
    keys=earlier()
    needles={TASKS[i]['case_id'].encode():i for i in members(47)}
    batches={ROSTER[i]['source_batch'].encode():i for i in members(47)}
    known={h.encode():i for h,i in keys.items()}
    env=load(MAC/'environment.json')
    profile=fingerprint(env)
    byvol=defaultdict(list)
    for a in raw:byvol[index[a]['delivery_volume']].append(a)
    scanned=set()
    collected=set()
    totals=Counter()
    hints=defaultdict(set)
    positions=defaultdict(set)
    for v,archives in sorted(byvol.items()):
        p=MATERIAL/'materials'/v
        require(p.stat().st_size==int(volumes[v]['bytes']) and hashfile(p)==volumes[v]['sha256'],'changed volume')
        with zipfile.ZipFile(p) as outer:
            names=Counter(outer.namelist())
            for a in sorted(archives):
                desc=index[a]
                name=desc['delivery_member']
                require(names[name]==1 and outer.getinfo(name).file_size==int(desc['file_size'])<650_000_000,'archive size')
                data=outer.read(name)
                require(sha(data)==desc['sha256'],'changed original archive')
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    del data
                    items=Counter(inner.namelist())
                    for n,(h,size) in sorted(raw[a].items()):
                        require(items[n]==1 and size==inner.getinfo(n).file_size,'ambiguous submember')
                        b=inner.read(n)
                        require(sha(b)==h,'member digest mismatch')
                        totals['checked']+=1
                        totals['empty']+=int(not b)
                        if n.rsplit('/',1)[-1] in ('Cargo.toml','Cargo.lock') and h not in collected:
                            if store and not (LOCKS/h).exists():
                                LOCKS.mkdir(parents=True,exist_ok=True)
                                with (LOCKS/h).open('xb') as out:out.write(b)
                            require(data_for(h)==b,'incorrect metadata cache')
                            collected.add(h)
                        if h in scanned or not size:continue
                        scanned.add(h)
                        for label in classify(b,env,profile):hints[label].add(h)
                        for key,items_ in [('case_marker',needles),('batch_marker',batches),('digest_reference',known)]:
                            for text,i in items_.items():
                                if text in b:positions[(i,key)].add(h)
                        if h in keys:positions[(keys[h],'whole_digest')].add(h)
                totals['originals']+=1
        print(v,len(archives),totals['checked'],flush=True)
    require(totals['checked']==112135,'not all members verified')
    require(set(p.name for p in LOCKS.iterdir())==collected,'unexpected extra cache metadata')
    report=dict(volumes=len(byvol),**totals,distinct_nonempty=len(scanned),selected_metadata=len(collected),
                member_set=fingerprint(sorted(scanned)),metadata_set=fingerprint(sorted(collected)),
                markers={k:len(v)for k,v in hints.items()},potential_new_receipts=len(hints['profile_digest']|
                hints['explicit_host']|hints['receipt_shape']|hints['scope_id']|hints['rustc_revision']|hints['rustc_digest']),
                missing={i:{k:len(positions[i,k])for k in ('case_marker','batch_marker','digest_reference','whole_digest')}
                    for i in members(47)})
    details={i:{k:sorted(positions[i,k])for k in ('case_marker','batch_marker','digest_reference','whole_digest')}for i in members(47)}
    compare({CONTROL/'unassigned-anchors.json':encoded(details),
             CONTROL/'unassigned-markers.json':encoded({k:sorted(v)for k,v in hints.items()})},store)
    return report

def validate(report):
    require(report['checked']==112135 and report['distinct_nonempty']>0 and report['metadata_set']
            and set(report['missing'])==set(members(47)),'unassigned evidence scope')
    return {'unassigned.json':encoded(report)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'original archives required')
    r=material_scan(a.create) if a.private else load(OUT/'P5.44/unassigned.json')
    output(44,validate(r),a.create)
    print(r)
