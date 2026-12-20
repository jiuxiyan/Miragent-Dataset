"""Validate preexisting archival references using opaque digests only. No log contents are exported."""
from register import *
from change_links import manifest
from pathlib import PurePosixPath as Pure
from functools import lru_cache
from unbound import AUDIT,hashfile
KINDS={'raw_run_log','audit_or_receipt','fixed_arm_raw_evidence','original_manifest','builder_record','environment'}

def json_object(raw):
    if not raw.lstrip().startswith(b'{'):return {}
    try:x=json.loads(raw,object_pairs_hook=unique)
    except (ValueError,UnicodeError):return {}
    return x if isinstance(x,dict)else {}
def unique(items):
    d=dict(items)
    require(len(d)==len(items),'ambiguous JSON keys')
    return d

def observed_inputs(i):
    @lru_cache(maxsize=64)
    def doc(h):
        b=blob(h)
        if b'"input_binding_before"'not in b:return {}
        return json_object(b)
    by=defaultdict(set)
    seen={}
    for m in original(i)['members']:
        h=m['sha256']
        if h==EMPTY:continue
        by[h].add(m['artifact_id'])
        if not KINDS.intersection(m['roles']):continue
        d=doc(h)
        if {'input_binding_sha256','input_binding_before','input_binding_after','log_sha256','timeout'}<=d.keys():
            seen[h]=d
    return by,seen

def roots(files,release):
    # Every src/**/*.rs member must be present at the same root with identical full SHA-256.
    result=Counter()
    for n,(_,h,_) in release.items():
        for path,digest in files.items():
            if (path==n or path.endswith('/'+n))and digest==h:
                result[path[:-len(n)]]+=1
    return {k for k,n in result.items()if n==len(release)and n}

def archived_checks():
    cat=AUDIT/'Miragent-Recovery-Inventory.csv'
    require(hashfile(cat)==load(EX.parent/'data/recovered/summary.json')['inventory_sha256'],'new recovery inventory')
    with cat.open(encoding='utf-8-sig',newline='') as f:
        known={r['sha256']for r in csv.DictReader(f) if r.get('sha256')}
    known.update(p.name for p in (STORE/'objects').glob('*/*'))
    rows=[];links=[];seen=set()
    for i in sorted(IDS):
        by,data=observed_inputs(i)
        if not data:continue
        require(not seen.intersection(data),'ambiguous work record')
        seen.update(data)
        lx=manifest(i)
        projects=original(i)['projects']
        valid={}
        for b in sorted({d['input_binding_sha256']for d in data.values()}):
            o=json_object(blob(b))
            names=o['files']
            require(isinstance(names,dict) and names and all(isinstance(s,str)and re.fullmatch('[a-f0-9]{64}',s)
                    for s in names.values()),'non-digest binding')
            require(o.get('file_count',len(names))==len(names),'binding size')
            found=0
            for p in projects:
                paired=False
                for file,digest in names.items():
                    if Pure(file).name!='Cargo.toml'or digest!=p['manifest_sha256']:continue
                    if names.get(file[:-len('Cargo.toml')]+'Cargo.lock')==p['lock_sha256']:paired=True
                found+=int(paired)
            old=roots(names,lx['old']);new=roots(names,lx['reference'])
            hits=[h for h,r in data.items()if r['input_binding_sha256']==b]
            valid[b]=dict(a_id=i,binding=b,files=len(names),receipt_references=len(hits),
               unique_source_roots_old=len(old),unique_source_roots_reference=len(new),
               views_with_paired_manifest_lock=found,compiler_inputs_proved=False)
            links.append(valid[b])
        for h,d in sorted(data.items()):
            b=d['input_binding_sha256'];log=d['log_sha256']
            require(re.fullmatch('[0-9a-f]{64}',log)and by[h]&by[b] and
                all(type(d[k])is bool for k in ('input_binding_before','input_binding_after','timeout')),
                'unrecognized receipt or binding')
            if log==EMPTY:status='empty'
            elif log in by and by[h]&by[log]&by[b]:
                require(blob(log),'blank archive record')
                status='in_same_archive'
            elif log in known:status='other_location'
            else:status='not_in_inventory'
            rows.append(dict(a_id=i,record=h,binding=b,precheck=d['input_binding_before'],postcheck=d['input_binding_after'],
                      log_digest=log,log_status=status,timeout=d['timeout'],current_target_credit=0))
    return rows,links

def render(rows,bindings):
    require(len({r['record']for r in rows})==len(rows),'duplicate record')
    links=keyed(bindings,'binding')
    require(Counter(r['binding']for r in rows)=={k:int(d['receipt_references'])for k,d in links.items()},
            'inconsistent binding usage')
    result=[]
    for i in sorted({r['a_id']for r in rows}):
        records=[r for r in rows if r['a_id']==i]
        b=[d for d in bindings if d['a_id']==i]
        require(i in IDS and b and all(links[r['binding']]['a_id']==i and str(r['precheck'])==str(r['postcheck'])=='True'
                 and r['log_status']in ('empty','other_location','not_in_inventory','in_same_archive')
                 and (r['log_digest']==EMPTY)==(r['log_status']=='empty') and int(r['current_target_credit'])==0 for r in records),
                 'input binding flags or ownership')
        require(all(str(k['compiler_inputs_proved'])=='False' and int(k['files'])>0 for k in b),'unproven input')
        same=[r for r in records if r['log_status']=='in_same_archive']
        c=Counter(r['log_status']for r in records)
        result.append(dict(a_id=i,phase=PLAN[i]['主阶段'],records=len(records),distinct_bindings=len(b),bound_logs=len(same),
          distinct_bound_logs=len({v['log_digest']for v in same}),in_other_location=c['other_location'],empty=c['empty'],
          not_in_inventory=c['not_in_inventory'],timeouts=sum(str(r['timeout'])=='True'for r in records),
          bindings_cover_both_trees=sum(min(int(r['unique_source_roots_old']),int(r['unique_source_roots_reference']))>0 for r in b),
          bindings_with_project_pairs=sum(int(r['views_with_paired_manifest_lock'])>0 for r in b),
          min_candidate_multiplicity=min(min(int(v['unique_source_roots_old']),int(v['unique_source_roots_reference']))for v in b),
          accepted_primary_pairs=0))
    total={k:sum(r[k]for r in result)for k in ('records','distinct_bindings','bound_logs','in_other_location','empty',
         'not_in_inventory','timeouts','bindings_cover_both_trees','bindings_with_project_pairs')}
    total.update(distinct_bound_logs=len({r['log_digest']for r in rows if r['log_status']=='in_same_archive'}),
                 cases=len(result),current_target_pairs=0)
    return {'registered-log-index.csv':table(rows),'binding-coverage.csv':table(bindings),
            'historical-integrity.csv':table(result),'historical-integrity.json':encoded(total)}
if __name__=='__main__':
    opt=flags()
    values=archived_checks() if opt.private else (view(52,'registered-log-index.csv'),view(52,'binding-coverage.csv'))
    save(52,render(*values),opt.create)
    print(view(52,'historical-integrity.json'))
