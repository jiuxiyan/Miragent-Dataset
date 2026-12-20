"""Verify the six missing entrypoints against the original delivery and every matching historical table."""
from core import *
from unbound import MATERIAL, AUDIT, contents, hashfile, earlier
from pathlib import Path
import argparse,io,zipfile,json,csv

DEST=OUT/'P5.47'
SIX=members(47)
AUDIT_NAME='Miragent-Recovery-Inventory-and-Audit.zip'
DATA=EX.parent/'data/recovered'
HISTORICAL_FORM='historical-source/original-a120.jsonl'
PATTERN=r'(?<![0-9a-fA-F])[a-fA-F0-9]{64}(?![0-9a-fA-F])'
REVIEW={'deferred','deferred per user instruction','pending'}
BOOLEANS=('actual_Miragent_consumer_tested','RAG_visibility','few_shot_visibility','candidate_payload_approved',
          'global_decontamination','repair_agent_visibility')

def mirror(downloads):
    expected={r['name']:r['sha256'] for r in load(DATA/'volumes.csv')}
    expected[AUDIT_NAME]=load(DATA/'summary.json')['audit_sha256']
    actual=sorted(p.name for p in downloads.iterdir() if p.name.lower().endswith('.zip') and 'miragent' in p.name.lower())
    require(actual==sorted(expected) and downloads==downloads.resolve(),'inspect any additional archives before treating these as mirrors')
    results=[]
    for name in actual:
        h=hashfile(downloads/name)
        require(h==expected[name],'unexpected delivery. Reopen archive checks')
        results.append(dict(name=name,size=(downloads/name).stat().st_size,sha256=h))
    return results

def originals():
    raw,meta,volumes=contents()
    keys=load(CONTROL/'unassigned-anchors.json')
    require(set(keys)==set(SIX),'anchor scope')
    wanted=set(keys[SIX[0]]['case_marker'])
    require(len(wanted)==13 and all(set(v['case_marker'])==wanted and not v['whole_digest'] for v in keys.values()),
            'new table reference')
    where=defaultdict(dict)
    for aid,records in sorted(raw.items(),key=lambda item:int(meta[item[0]]['file_size'])):
        for path,(h,size) in records.items():
            if h in wanted:
                require(path.endswith('.jsonl'),'unexpected table type')
                where[aid][path]=(h,size)
                wanted.remove(h)
    require(not wanted,'unlinked member')
    tables={}
    for aid,items in where.items():
        a=meta[aid]
        with zipfile.ZipFile(MATERIAL/'materials'/a['delivery_volume']) as outer:
            require(outer.namelist().count(a['delivery_member'])==1,'ambiguous member')
            b=outer.read(a['delivery_member'])
            require(sha(b)==a['sha256'],'different original archive')
        with zipfile.ZipFile(io.BytesIO(b)) as inner:
            for n,(h,size) in items.items():
                require(inner.namelist().count(n)==1,'ambiguous submember')
                data=inner.read(n)
                require(sha(data)==h and len(data)==size,'different original table')
                records=[json.loads(line) for line in data.splitlines() if line.strip()]
                keyed(records,'case_id')
                tables[h]=records
    require(len(tables)==13,'lost historical sources')
    return tables

def inspect():
    anchors=earlier()
    with zipfile.ZipFile(AUDIT/AUDIT_NAME) as z:
        full=keyed([json.loads(line) for line in z.read(HISTORICAL_FORM).splitlines()],'case_id')
    ids=keyed([{'a_id':i,'case_id':t['case_id']} for i,t in TASKS.items()],'case_id')
    require(set(full)==set(ids) and len(full)==120,'different inventory population')
    docs=originals()
    before=defaultdict(list)
    files=[]
    delivery=None
    for h,rows in sorted(docs.items()):
        keep=[r for r in rows if r['case_id']in ids]
        if 'a_id' in rows[0]:
            require(delivery is None and len(keep)==len(rows)==120,'duplicate index')
            delivery=keyed(keep,ids=IDS)
            require(all(r['case_id']==TASKS[i]['case_id'] and r['source_sha256']==TASKS[i]['source_sha256']
                for i,r in delivery.items()),'delivery source mismatch')
            label='delivery_index'
        else:
            label='catalog'
            for r in keep:
                i=ids[r['case_id']]['a_id']
                require('a_id'not in r and r['crate_name']==TASKS[i]['crate'],'wrong catalog record')
                before[i].append(r)
        files.append(dict(table_type=label,rows=len(rows),same_case_id=len(keep),
              matches_six=sum(ids[r['case_id']]['a_id']in SIX for r in keep),table_sha256=h))
    require(delivery is not None,'missing delivery index')
    facts=[]
    missing=[]
    recovered=keyed(DATA/'cases.csv',ids=IDS)
    cas={p.name for p in (STORE/'objects').glob('*/*') if p.is_file()}
    require(len(cas)==8762,'changed object set')
    with (AUDIT/'Miragent-Recovery-Inventory.csv').open(encoding='utf-8-sig',newline='') as f:
        indexed={r['sha256'] for r in csv.DictReader(f)}
    require(not set(anchors).intersection(indexed|cas),'new whole-object match')
    for i in sorted(IDS):
        d=full[TASKS[i]['case_id']]
        require(d['snapshot_batch']==ROSTER[i]['source_batch'],'original source batch')
        prior=before[i]
        all_records=prior+[d]
        for r in all_records:
            require(r['human_review_status'] in REVIEW and all(r.get(k,False)is False for k in BOOLEANS)
                and r.get('miragent_or_baseline_runs',0)==0,'inspect a new historical declaration')
        changed=sorted({r['snapshot_batch'] for r in prior if r['snapshot_batch']!=d['snapshot_batch']})
        facts.append(dict(a_id=i,source_batch=d['snapshot_batch'],prior_rows=len(prior),
            same_record=sum(r==d for r in prior),same_batch=sum(r['snapshot_batch']==d['snapshot_batch'] for r in prior),
            other_batches=' '.join(changed),human_review=d['human_review_status'],prior_pending=sum(
            r['human_review_status']=='pending' for r in prior),prior_deferred=sum(r['human_review_status']=='deferred' for r in prior),
            prior_deferred_on_request=sum(r['human_review_status']=='deferred per user instruction' for r in prior),
            zero_declared=int('miragent_or_baseline_runs'in d),prior_zero_rows=sum('miragent_or_baseline_runs'in r for r in prior),
            **{k+'_false':int(k in d) for k in BOOLEANS},usage='unknown'))
        if i not in SIX:continue
        inventory=delivery[i]
        item=original(i)
        hashes=set(h.lower() for r in all_records for h in re.findall(PATTERN,json.dumps(r)))
        releases={TASKS[i]['source_sha256'],TASKS[i]['reference_sha256']}
        links={k for k,v in anchors.items() if v==i}
        require(len(releases)==2 and hashes-{EMPTY}==releases|links and len(prior)==12 and
                all(r==d for r in prior) and inventory['harness_status']=='original_trigger_not_recovered'
                and inventory['source_included']is True and inventory['harness_project_count']==inventory['harness_rust_files']==0
                and int(recovered[i]['entry_hashes'])==0,'potential original entry. Reopen the case')
        roles=Counter(role for m in item['members']for role in m['roles'])
        require(set(roles)=={'source_archive','environment'} and all(blob(m['sha256']) for m in item['members']),
                'recheck assigned roles')
        missing.append(dict(a_id=i,source_batch=d['snapshot_batch'],repeated_records=len(prior),delivery_rows=1,
            release_digests=len(releases),other_queries=len(links),empty_hash_referenced=int(EMPTY in hashes),
            other_whole_hits=len(links&(indexed|cas)),package_files=roles['source_archive'],
            environment_files=roles['environment'],original_projects=inventory['harness_project_count'],
            original_entrypoints=inventory['harness_rust_files'],original_binding='missing',
            inline_metadata_only=keyed(OUT/'P5.44/coverage.csv')[i]['inline_version_only'],formal_credit=0))
    return files,facts,missing

def render(files,facts,missing,copies):
    earlier_summary=load(OUT/'P5.44/unassigned.json')['missing']
    volume_index=keyed(DATA/'volumes.csv','name')
    mirror_map=keyed(copies,'name')
    require(set(mirror_map)==set(volume_index)|{AUDIT_NAME} and
            all(int(mirror_map[n]['size'])==int(v['bytes']) and mirror_map[n]['sha256']==v['sha256']
             for n,v in volume_index.items()) and mirror_map[AUDIT_NAME]['sha256']==load(DATA/'summary.json')['audit_sha256'],
             'cannot establish duplicate copies')
    for f in files:
        require(int(f['matches_six'])==len(SIX) and int(f['rows'])>=int(f['same_case_id'])>=6,'table scope')
    require(len(keyed(files,'table_sha256'))==13 and Counter(f['table_type']for f in files)=={'catalog':12,'delivery_index':1},
            'incomplete historical tables')
    rows=keyed(facts,ids=IDS)
    for i,r in rows.items():
        require(r['source_batch']==ROSTER[i]['source_batch']and r['usage']=='unknown' and r['human_review'] in REVIEW
              and 0<=int(r['same_record'])<=int(r['same_batch'])<=int(r['prior_rows'])<=12 and
              int(r['prior_rows'])==sum(int(r[k])for k in ['prior_pending','prior_deferred','prior_deferred_on_request'])
              and bool(r['other_batches'])==(int(r['same_batch'])<int(r['prior_rows'])) and
              all(int(r[k])in (0,1)for k in ['zero_declared',*[f+'_false' for f in BOOLEANS]]),'invalid declaration')
    def total(col,source=facts):return sum(int(r[col]) for r in source)
    require(total('prior_rows')==sum(int(r['same_case_id'])for r in files if r['table_type']=='catalog'),'row count')
    q7=keyed(EX/'bulk/q7/missing.csv')
    for i,v in keyed(missing,ids=SIX).items():
        require(int(v['repeated_records'])==int(rows[i]['same_record'])==12 and
            int(v['delivery_rows'])==1 and earlier_summary[i]['case_marker']==13 and
            earlier_summary[i]['batch_marker']==12 and earlier_summary[i]['whole_digest']==0
            and v['source_batch']==q7[i]['source_batch']==rows[i]['source_batch'] and
            int(v['other_queries'])==int(q7[i]['full_digest_queries'])and int(v['release_digests'])==2 and
            int(v['empty_hash_referenced'])==int(int(q7[i]['empty_markers'])>0)and int(v['package_files'])==1
            and int(v['environment_files'])>0 and v['original_binding']=='missing'and all(int(v[k])==0 for k in
            ['other_whole_hits','original_projects','original_entrypoints','formal_credit']),'unverified recovery')
    report=dict(mirrored_zips=len(copies),mirrored_bytes=total('size',copies),new_archives=0,
        original_catalog=len(rows),matched_tables=len(files),distinct_historical_ids=sum(int(r['prior_rows'])>0 for r in facts),
        earlier_catalog_matches=total('prior_rows'),earlier_equal_records=total('same_record'),
        other_batch_rows=total('prior_rows')-total('same_batch'),
        other_batch_cases=[r['a_id'] for r in facts if r['other_batches']],
        original_review=dict(Counter(r['human_review']for r in facts)),
        original_zero_run_statements=total('zero_declared'),earlier_zero_run_statements=total('prior_zero_rows'),
        original_negatives={k:total(k+'_false')for k in BOOLEANS},
        missing_cases=len(SIX),unchanged_descriptions=total('repeated_records',missing),
        nonrelease_queries=total('other_queries',missing),whole_object_hits=total('other_whole_hits',missing),
        inline_metadata_only=total('inline_metadata_only',missing),originals_recovered=0,
        unknown_usage_groups=len(GROUPS),conditional_max=len(IDS)-len(SIX),newly_frozen=0)
    return {'mirrors.csv':table(copies),'tables.csv':table(files),'history.csv':table(facts),
            'missing.csv':table(missing),'summary.json':encoded(report)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    p.add_argument('--downloads',type=Path)
    a=p.parse_args()
    require(not a.create or a.private and a.downloads,'original copies required')
    mirrors=mirror(a.downloads) if a.downloads else load(DEST/'mirrors.csv')
    data=inspect() if a.private else (load(DEST/'tables.csv'),load(DEST/'history.csv'),load(DEST/'missing.csv'))
    output(47,render(*data,mirrors),a.create)
    print(load(DEST/'summary.json'))
