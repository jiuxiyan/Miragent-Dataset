"""Cross-check the six missing records by source identity, alias, and release pair in archived catalogs."""
from register import *
from unbound import MATERIAL,AUDIT,ARCHIVE_SHA,hashfile
import zipfile,io
from pathlib import PurePosixPath

MISSING=cohort(57)
def history():
    f=AUDIT/'Miragent-Recovery-Inventory-and-Audit.zip'
    require(hashfile(f)==load(EX.parent/'data/recovered/summary.json')['audit_sha256'],'audit integrity')
    with zipfile.ZipFile(f)as z:
        allrows=keyed([json.loads(s)for s in z.read('historical-source/original-a120.jsonl').splitlines()],'case_id')
    return {i:allrows[TASKS[i]['case_id']]for i in PLAN}

def structured():
    path=AUDIT/'Miragent-Recovery-Archive-Index.csv'
    require(hashfile(path)==ARCHIVE_SHA,'archive index')
    index=keyed(path,'artifact_id')
    volumes=keyed(EX.parent/'data/recovered/volumes.csv','name')
    require(len(index)==431 and {v['delivery_volume']for v in index.values()}==set(volumes),'archive scope')
    for v in sorted(volumes):
        path=MATERIAL/'materials'/v
        require(path.resolve()==path and path.stat().st_size==int(volumes[v]['bytes']),'volume path')
        with zipfile.ZipFile(path)as z:
            names=Counter(z.namelist())
            for a,r in index.items():
                if r['delivery_volume']!=v:continue
                n=r['delivery_member']
                require(names[n]==1 and z.getinfo(n).file_size==int(r['file_size'])<500_000_000,'catalog member')
                b=z.read(n)
                require(sha(b)==r['sha256'],'unverified artifact')
                ext=PurePosixPath(n).suffix.lower()
                if ext!='.zip':
                    if ext in {'.jsonl','.csv','.json'}:yield a,False,ext,b
                    continue
                yield a,False,'.zip',b''
                with zipfile.ZipFile(io.BytesIO(b))as sub:
                    del b
                    for m in sub.infolist():
                        ext=PurePosixPath(m.filename).suffix.lower()
                        if not m.file_size or ext not in {'.jsonl','.csv','.json'}:continue
                        require(0<m.file_size<=64*1024**2,'oversize metadata')
                        yield a,True,ext,sub.read(m)

def aliases(d):
    return {x.casefold() for x in d.get('alias_ids')or[] if isinstance(x,str)and len(x)>3}
def pair(d):
    return (d.get('crate_name'),d.get('vulnerable_version')or d.get('vulnerable_validation_version'),
            d.get('fixed_version')or d.get('fixed_validation_version'))

def identify(ext,b,r,i):
    cid=r['case_id']
    if ext=='.csv':
        d=keyed(list(csv.DictReader(io.StringIO(b.decode('utf-8-sig')))),'case_id')[cid]
        if 'comparison'in d:
            obj=json.loads(d['comparison'])['existing']
            require(obj.get('case_id')==cid and all(v==r.get(k)for k,v in obj.items()),'changed comparison')
            return 'subset'
        if 'existing_record'in d:
            require(json.loads(d['existing_record'])==r,'different pre-existing record')
            return 'copy'
        require(d.get('a_id')==i,'incorrect release index')
        if 'harness_project_count'in d:
            require(d['harness_project_count']==d['harness_rust_files']=='0'and d['source_sha256']==TASKS[i]['source_sha256'],'changed attachment')
            return 'release'
        require('missing_item'in d,'different index row')
        return 'missing'
    subject=json.loads(b)
    if isinstance(subject,dict)and subject.get('case_id')==cid:
        require(subject['a_id']==i and not subject['harness_projects']and subject['source_sha256']==TASKS[i]['source_sha256'],'new project assignment')
        return 'release'
    if isinstance(subject,list):
        rows=[v for v in subject if v.get('case_id')==cid]
        if rows:
            require(len(rows)==1 and all(r.get(k)==v for k,v in rows[0].items()),'different earlier description')
            return 'short'
    if isinstance(subject,dict)and cid in subject.get('decisions',{}):
        require(cid not in json.dumps(subject['supplemented_records']),'new historical supplement')
        return 'dedup'
    require(cid.encode()not in b,'unexpected case-specific record')
    return 'indirect'

def find():
    hist=history()
    ref={i:hist[i] for i in MISSING}
    owners={r['case_id']:i for i,r in ref.items()}
    counts=Counter()
    jsonl_at=defaultdict(set)
    variants=defaultdict(Counter)
    related=defaultdict(set)
    values=defaultdict(set)
    got=set()
    seen=set()
    meta=defaultdict(Counter)
    digests=defaultdict(set)
    needles={i:tuple(s.encode()for s in [*aliases(d),d['case_id'].lower(),batch(i).lower()])for i,d in ref.items()}
    require(all(batch(i)==r['snapshot_batch']and aliases(r) and all(pair(r)) for i,r in ref.items()),'identity missing')
    for aid,inner,ext,b in structured():
        place='member'if inner else 'direct'
        counts[place+ext]+=1
        if ext=='.zip':continue
        h=sha(b)
        if ext=='.jsonl':jsonl_at[h].add(place)
        if (h,ext)in seen:continue
        seen.add((h,ext))
        counts['unique'+ext]+=1
        if ext=='.jsonl':
            for line in b.splitlines():
                if not line.strip():continue
                try:d=json.loads(line)
                except (ValueError,UnicodeError):d=None
                if not isinstance(d,dict):
                    require(not any(k in line.lower()for ns in needles.values()for k in ns),'unresolved identity link')
                    counts['nonrecord_lines']+=1
                    continue
                counts['catalog_rows']+=1
                c=d.get('case_id','')
                for i,v in ref.items():
                    if c==v['case_id']:
                        label='exact'if d==v else 'input_link'if d.get('source_sha256')==TASKS[i]['source_sha256']else 'different'
                        variants[i][place+'_'+label]+=1
                        if label=='exact':digests[i].add(h)
                    elif aliases(d)&aliases(v) or pair(d)==pair(v):
                        variants[i]['alternative_rows']+=1
                        related[i].add(owners.get(c,'other'))
        else:
            folded=b.lower()
            for i in MISSING:
                ns=needles[i]
                if not any(k in folded for k in ns):continue
                label=place+ext
                meta[i][label]+=1
                values[i].add(h)
                if inner:
                    meta[i][identify(ext,b,ref[i],i)]+=1
                if not inner and ext=='.csv':
                    rows=keyed(list(csv.DictReader(io.StringIO(b.decode('utf-8-sig')))))
                    require(rows[i]['case_id']==ref[i]['case_id']and rows[i]['snapshot_batch']==batch(i),'crosswalk')
                    got.add(i)
    require(got==set(ref),'crosswalk coverage')
    inventory=AUDIT/'Miragent-Recovery-Inventory.csv'
    require(hashfile(inventory)==load(EX.parent/'data/recovered/summary.json')['inventory_sha256'],'inventory hash')
    stats=defaultdict(dict)
    with inventory.open(encoding='utf-8-sig',newline='')as f:
        for r in csv.DictReader(f):
            i=r['catalog_id']
            if i not in ref or r['recovery_status']!='recovered_metadata_only':continue
            require(r['case_id']==ref[i]['case_id'] and r['snapshot_batch']==batch(i) and
                    r['sha256']not in stats[i],'ambiguous catalog')
            stats[i][r['sha256']]=r['artifact_id']
    rows=[]
    for i in MISSING:
        t=variants[i]
        c=meta[i]
        picked=set(stats[i])&digests[i]
        rows.append(dict(a_id=i,original_batch=batch(i),metadata_pointers=len(stats[i]),
              manifest_links=len(picked),index_links=len(set(stats[i])&values[i]),
              unclassified_pointers=len(set(stats[i])-digests[i]-values[i]),
              direct_only=sum(jsonl_at[h]=={'direct'}for h in digests[i]),
              nested_only=sum(jsonl_at[h]=={'member'}for h in digests[i]),
              both=sum(len(jsonl_at[h])==2 for h in digests[i]),delivery_record=t['member_input_link'],
              exact_csv=c['copy'],subset_csv=c['subset'],subset_json=c['short'],source_confirmations=c['release'],
              missing_index=c['missing'],dedup_only=c['dedup'],indirect=c['indirect'],
              variant_rows=t['direct_different']+t['member_different']+t['direct_input_link'],
              other_matching_rows=t['alternative_rows'],related=' '.join(sorted(related[i])),
              other_json=c['direct.json']+c['member.json'],nested_csv=c['member.csv'],
              evidence_digest=fingerprint(sorted(digests[i]|values[i]))))
    return rows,dict(counts)

def render(rows,counts):
    a=keyed(rows,ids=MISSING)
    links=keyed(OUT/'P5.47/missing.csv',ids=MISSING)
    group={'A-039','A-040','A-041'}
    for i,d in a.items():
        alt=group-{i}if i in group else set()
        val=lambda k:int(d[k])
        require(d['original_batch']==batch(i)==links[i]['source_batch'] and BASE[i]['G1_entry']=='missing'
          and val('metadata_pointers')==val('manifest_links')+val('index_links')==63 and
          val('manifest_links')==val('direct_only')+val('both')==62 and val('nested_only')==1
          and all(val(k)==1 for k in ('delivery_record','missing_index','dedup_only'))
          and not val('unclassified_pointers')and not val('variant_rows') and
          val('source_confirmations')==2 and val('subset_json')==int(i in {'A-004','A-040'})
          and val('exact_csv')==val('subset_csv')==2 and val('nested_csv')==6 and
          val('indirect')+val('subset_json')+2==val('other_json')and
          set(d['related'].split())==alt and val('other_matching_rows')==len(alt)*63 and
          re.fullmatch('[0-9a-f]{64}',d['evidence_digest']),'reopen missing lineage')
    require(counts['direct.zip']==209 and counts['direct.jsonl']==138 and counts['unique.jsonl']==839
            and counts['unique.json']==17097 and counts['unique.csv']==86 and counts['nonrecord_lines']==5,
            'metadata inventory')
    summary=dict(**blocked(57,a),technical=0,missing=list(a),recovered=0,conditional_ceiling=len(PLAN)-len(a),
        earlier_short_rows=sum(int(d['subset_json'])for d in rows),catalog_records=counts['catalog_rows'],
        catalog_links=sum(int(d['metadata_pointers'])for d in rows),csv_exact=sum(int(d['exact_csv'])for d in rows),
        csv_subsets=sum(int(d['subset_csv'])for d in rows),other_cohort_links=0)
    return {'origin.csv':table(rows),'scan.json':encoded(counts),'summary.json':encoded(summary)}
if __name__=='__main__':
    arg=flags()
    rows,counts=find()if arg.private else(view(57,'origin.csv'),view(57,'scan.json'))
    save(57,render(rows,counts),arg.create)
    print(view(57,'summary.json'))
