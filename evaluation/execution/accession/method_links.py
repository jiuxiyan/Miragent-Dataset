"""Compare opaque identifiers in the historical evaluation material. No remote queries or code execution."""
from register import *
from intake import gate
from origin_links import history as baseline,aliases
import usage_delta as delta
from projects import tomllib
import subprocess

PRIOR_METHODS=('ub_example_library','heldout_eval_private_cve','halurust','experiments',
    'Miragent-main/ub_example_library','Miragent-main/heldout_eval_private_cve',
    'Miragent-artifact-anonymous/ub_example_library','Miragent-artifact-anonymous/heldout_eval_private_cve',
    'Miragent-artifact-anonymous/miragent','Miragent-artifact-anonymous/scripts')
MORE=('cve_dataset_audit','pilot_study','Miragent-main/artifact','Miragent-main/docs',
    'Miragent-main/semantic_consistency_eval','semantic_consistency_eval','Miragent-ISSTA/paper',
    'Miragent-artifact-anonymous/datasets_miri','Miragent-artifact-anonymous/datasets_cve',
    'Miragent-artifact-anonymous/docs')
GR=keyed(view(49,'groups.csv'),'group',ids=set(GROUPS))
FIRST=set(i for g,r in GR.items()if r['first_wave']=='True' for i in r['members'].split())
ORDER=sorted(PLAN,key=lambda i:i not in FIRST)

def git_objects(root,kind,earlier):
    revs,files=delta.history(root,kind)
    digest={}
    require(len(revs)==earlier['commits'] and fingerprint(sorted(revs))==earlier['commit_set'] and
        len(files)==earlier['blobs'],'historical method commits changed')
    with subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)as proc:
        for key,n in sorted(files.items()):
            require(n<=delta.MAX,'historical object too large')
            proc.stdin.write(key+b'\n')
            proc.stdin.flush()
            require(proc.stdout.readline().split()==[key,b'blob',str(n).encode()],'git response')
            data=proc.stdout.read(n)
            require(len(data)==n and proc.stdout.read(1)==b'\n','git stream incomplete')
            digest[key.decode()]=sha(data)
            yield key.decode(),data
        proc.stdin.close()
        require(proc.wait()==0,'git read failed')
    require(fingerprint(digest)==earlier['inventory'],'history changed')

def files(root):
    prior=load(MAC/'usage/inventory.json')
    old=load(OUT/'P5.39/additional.json')['inventories']
    inventory={}
    paths=set()
    for sub in PRIOR_METHODS:
        for f in sorted((root/sub).rglob('*')):
            if f.suffix not in ('.py','.json','.csv','.rs','.jsonl','.md','.txt','.toml'):continue
            if f.is_symlink()or not f.is_file()or {'target','.git','__pycache__'}&set(f.parts):continue
            b=original_bytes(f)
            rel=f.relative_to(root).as_posix()
            paths.add(f);inventory[rel]=sha(b)
            yield 'base',rel,b
    require(fingerprint(inventory)==prior['method_set_digest']and len(inventory)==prior['method_files'],'changed method inventory')
    inventory={}
    for f in delta.paths(root):
        b=original_bytes(f)
        rel=f.relative_to(root).as_posix()
        paths.add(f);inventory[rel]=sha(b)
        yield 'runs',rel,b
    require(fingerprint(inventory)==old['working']['inventory']and len(inventory)==old['working']['files'],'changed runs')
    for k,repo in [('research',root),('artifact',root/'Miragent-artifact-anonymous')]:
        for rel,b in git_objects(repo,k,old[k]):yield k,rel,b
    extensions=delta.SUFFIX|{'.tex','.lock'}
    for sub in (*MORE,*PRIOR_METHODS,*delta.ALSO):
        base=root/sub
        for directory,dirs,entries in os.walk(base):
            dirs[:]=sorted(d for d in dirs if d not in delta.OMIT and not d.startswith(('target_','.','venv','env')))
            for name in sorted(entries):
                f=Path(directory)/name
                if f in paths or f.is_symlink()or not f.is_file()or f.suffix.lower()not in extensions:continue
                if f.suffix.lower()=='.lock'and f.name!='Cargo.lock':continue
                require(f.stat().st_size<=delta.MAX,'large object outside coverage')
                paths.add(f)
                yield 'additional',f.relative_to(root).as_posix(),original_bytes(f)
    for f in sorted((root/'Miragent-artifact-anonymous/cve_crates').glob('*/Cargo.toml')):
        if not f.is_symlink()and f.is_file()and f not in paths:
            yield 'manifests',f.relative_to(root).as_posix(),original_bytes(f)

def catalog():
    data=baseline()
    sources=gate.production()[3]
    labels=defaultdict(set)
    commits=defaultdict(set)
    prompts=defaultdict(set)
    packages=defaultdict(set)
    snippets=defaultdict(set)
    for i in ORDER:
        t=TASKS[i];d=data[i]
        require(d['case_id']==t['case_id']and d['snapshot_batch']==batch(i),'case metadata changed')
        for sym in aliases(d):
            require(re.fullmatch('[a-z]+-[a-z0-9-]+',sym),'historical alias form')
            labels[sym.encode()].add(i)
        for c in sources[i]['fix_commits']:
            require(re.fullmatch('[0-9a-f]{40}',c),'commit tag')
            commits[c.encode()].add(i)
        llm=d.get('llm_provenance')
        if isinstance(llm,dict)and llm.get('prompt_version'):
            p=llm['prompt_version'].encode().lower()
            require(12<=len(p)<=64,'unscoped prompt name')
            prompts[p].add(i)
        for key in ('version','reference_endpoint'):
            v=t[key]
            if v and re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][\w.-]+)?',v):
                packages[t['crate'],v].add((i,'old'if key=='version'else 'reference'))
        for member in original(i)['members']:
            h=member['sha256']
            if h!=EMPTY and set(member['roles'])&{'functional_test','harness_entry'}:
                snippets[h].add(i)
    return data,labels,commits,prompts,packages,snippets

def structured(name,b):
    if Path(name).name not in {'Cargo.lock','Cargo.toml'}:return
    try:d=tomllib.loads(b.decode('utf-8-sig'))
    except (ValueError,UnicodeError):return
    if Path(name).name=='Cargo.lock':
        for row in d.get('package',[]):
            if isinstance(row,dict):yield 'locked',row.get('name'),row.get('version')
    else:
        p=d.get('package',{})
        if isinstance(p,dict)and isinstance(p.get('version'),str):yield 'declared',p.get('name'),p.get('version')
        for group in ['dependencies','build-dependencies','dev-dependencies']:
            for k,spec in d.get(group,{}).items():
                if isinstance(spec,dict):
                    k,spec=spec.get('package',k),spec.get('version')
                if isinstance(spec,str)and re.fullmatch(r'=[ ]*\d+\.\d+\.\d+(?:[-+][\w.-]+)?',spec):
                    yield 'exact_dependency',k,spec[1:].strip()

def normalize(b):return b.replace(b'\r\n',b'\n').strip()
def inspect(root):
    rec,labels,commits,prompts,packages,inputs=catalog()
    norm=defaultdict(set)
    for pin,owners in inputs.items():
        raw=normalize(blob(pin))
        if len(raw)>=96:norm[sha(raw)].update(owners)
    needles=re.compile(rb'(?<![a-z0-9])(?:'+b'|'.join(map(re.escape,sorted(labels,key=len,reverse=True)))+rb')(?![a-z0-9-])')
    git=re.compile(rb'(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])')
    counts=Counter();objects=defaultdict(dict);seen=set()
    hits=defaultdict(lambda:defaultdict(set))
    contents=defaultdict(list)
    catalog_digest=fingerprint([sorted(x.decode()for x in m)for m in (labels,commits,prompts)])
    require(len(FIRST)==16 and len(ORDER)==120,'incorrect priority')
    def add(kind,area,rel,h,subjects):
        for i in subjects:
            hits[i][kind].add(h)
            contents[i].append(dict(kind=kind,area=area,ref=rel,digest=h))
    for kind,rel,b in files(root):
        h=sha(b)
        counts[kind]+=1;objects[kind][rel]=h
        seen.add(h)
        key=b.lower()
        aliases_here=set(needles.findall(key))
        for token in aliases_here:add('alias',kind,rel,h,labels[token])
        for token in set(git.findall(key))&commits.keys():add('commit',kind,rel,h,commits[token])
        for sym,subjects in prompts.items():
            if sym in key:add('collection_prompt',kind,rel,h,subjects)
        if Path(rel).suffix in ('.rs','.txt','.md','.py')or kind in ('research','artifact'):
            x=sha(normalize(b))
            if x in norm:add('normalized_file',kind,rel,h,norm[x])
        for how,name,version in structured(rel,b):
            for i,side in packages.get((name,version),()):
                add(how+'_'+side,kind,rel,h,[i])
    details=[]
    for i in ORDER:
        d=rec[i];a=hits[i]
        ll=d.get('llm_provenance')
        prm=ll.get('prompt_version','')if isinstance(ll,dict)else ''
        record=dict(a_id=i,priority='first'if i in FIRST else 'other',group=BASE[i]['group'],source=batch(i),
          registered_aliases=len(aliases(d)),registered_commit_tags=sum(i in v for v in commits.values()),
          prompt_recorded=int(bool(prm)),method_zero_reported=int(d.get('miragent_or_baseline_runs')==0),
          consumer_untested=int(d.get('actual_Miragent_consumer_tested')is False),
          retrieval_restricted=int(d.get('RAG_visibility')is False and d.get('few_shot_visibility')is False))
        for k in ('alias','commit','collection_prompt','normalized_file','declared_old','locked_old','exact_dependency_old',
                  'declared_reference','locked_reference','exact_dependency_reference'):
            record[k]=len(a[k])
        record.update(exact_same_file=len(a['alias']&a['commit']),distinct_files=len(set().union(*a.values())),
                      scoped_hits=fingerprint(contents[i]),usage='unknown')
        details.append(record)
    stats=dict(areas=dict(counts),unique_files=len(seen),inventory={k:fingerprint(d)for k,d in objects.items()},
           identity_digest=catalog_digest,alias_keys=len(labels),commit_keys=len(commits),prompt_keys=len(prompts),
           restricted_inputs=len(inputs),comparable_normalized=len(norm),structured_pairs=len(packages))
    return details,stats,contents

def tree_hashes(root,i,side):
    from catalog import archives
    import tarfile
    _,path,expected=next(r for r in archives(TASKS[i])if r[0]==side)
    require(sha(original_bytes(path))==expected,'wrong archive')
    published={};local={}
    with tarfile.open(path,'r:gz')as z:
        for x in z:
            if x.isfile()and x.name.startswith(path.stem+'/src/')and x.name.endswith('.rs'):
                n=x.name.split('/',1)[1]
                require(n not in published and '..'not in n.split('/'),'bad source locator')
                published[n]=sha(z.extractfile(x).read())
    for p in sorted((root/'src').rglob('*.rs')):
        if p.is_file():local[p.relative_to(root).as_posix()]=sha(original_bytes(p))
    common=sum(published.get(n)==v for n,v in local.items())
    return dict(local_files=len(local),release_files=len(published),exact_bytes=common,
                same=int(bool(local)and local==published),joint_digest=fingerprint([local,published]))

def compare_roles(root,rows,stats,detail,create):
    rec=baseline()
    held=load(root/'heldout_eval_private_cve/manifests/cve_dataset_manifest_v1.json')['cases']
    audit=load(root/'cve_dataset_audit/manifest.csv')
    study=load(root/'experiments/contrastive_guidance_cve10_seed20260925/study_manifest.json')['selected_cves']
    sources=[]
    for r in rows:
        i=r['a_id'];key=aliases(rec[i]);events=detail[i]
        part=[x for x in held if x['case_id'].lower()in key]
        k=[x for x in audit if x['cve_id'].lower()in key]
        r.update(heldout_alias_rows=len(part),same_project_name=sum(x['project'].lower()==TASKS[i]['crate'].lower()for x in part),
                 old_audit_alias_rows=len(k),study_selection_aliases=sum(x.lower()in key for x in study),
                 log_alias_objects=len({e['digest']for e in events if e['area']=='runs'and e['ref'].endswith('.log')
                    and e['kind']=='alias'}))
        for e in events:
            if e['kind']not in {'declared_old','declared_reference'}:continue
            p=root/e['ref']
            require(root in p.parents and sha(original_bytes(p))==e['digest'],'source manifest changed')
            role='legacy_audit'if e['ref'].startswith('cve_dataset_audit/')else 'artifact'
            side=e['kind'][9:]
            sources.append(dict(a_id=i,source=role,side=side,**tree_hashes(p.parent,i,side)))
        same={d['side'] for d in sources if d['a_id']==i and d['same']}
        r.update(exact_old_src=int('old'in same),exact_ref_src=int('reference'in same))
    stats.update(legacy_cases=len(held),audit_cases=len(audit),study_cases=len(study))
    root_dir=DATA/'method-links'
    output={root_dir/(i+'.json'):encoded(dict(a_id=i,scope=SCOPE,method_overlaps=events,
              review_status='unverified',transmission='none'))for i,events in detail.items()if events}
    compare(output,create)
    require({p for p in root_dir.rglob('*')if p.is_file()or p.is_symlink()}==set(output),'extra method links')
    return rows,stats,sources

def render(rows,stats,sources):
    checked=keyed(rows,ids=IDS)
    history=keyed(OUT/'P5.47/history.csv',ids=IDS)
    prior=keyed(OUT/'P5.39/groups.csv','group',ids=set(GR))
    require([r['a_id']for r in rows]==ORDER and len(FIRST)==16 and stats['areas']['base']==1711 and
          (stats['legacy_cases'],stats['audit_cases'],stats['study_cases'])==(62,65,10),'method scope drift')
    for s in sources:
        exact,matched,a,b=map(int,(s['same'],s['exact_bytes'],s['local_files'],s['release_files']))
        require(s['a_id']in IDS and s['side']in ('old','reference') and s['source']in ('legacy_audit','artifact')and
                0<=matched<=min(a,b) and bool(exact)==(0<matched==a==b)
                and re.fullmatch('[a-f0-9]{64}',s['joint_digest']),'different release evidence')
    for i,r in checked.items():
        k=lambda name:int(r[name])
        was=history[i]
        require((i in FIRST)==(r['priority']=='first')and r['usage']=='unknown'and r['source']==batch(i)
            and r['group']==BASE[i]['group'] and k('method_zero_reported')==int(was['zero_declared'])
            and k('consumer_untested')==int(was['actual_Miragent_consumer_tested_false'])
            and k('retrieval_restricted')==int(was['RAG_visibility_false'])*int(was['few_shot_visibility_false'])
            and k('same_project_name')<=k('heldout_alias_rows')and
            k('exact_same_file')<=min(k('alias'),k('commit'))and
            bool(k('distinct_files'))==(r['scoped_hits']!=fingerprint([])),'unsupported historical claim')
        for side,suffix in [('old','old'),('reference','ref')]:
            selected=[x for x in sources if x['side']==side and x['a_id']==i]
            # De-duplicate manifest bytes for hits. Compare each actual directory for tree identity.
            multiplicity=k('declared_'+side)
            require(bool(k('exact_'+suffix+'_src'))==any(int(x['same'])for x in selected)and
                    bool(multiplicity)==bool(selected)and 0<=multiplicity<=len(selected),'source count')
    grouping=[]
    keys=['distinct_files','alias','commit','normalized_file','heldout_alias_rows','log_alias_objects','exact_old_src',
        'exact_ref_src','study_selection_aliases','prompt_recorded','collection_prompt','method_zero_reported',
        'consumer_untested','retrieval_restricted']
    for g,t in GR.items():
        ids=t['members'].split()
        hit=lambda name:' '.join(i for i in ids if int(checked[i][name]))
        grouping.append(dict(group=g,members=t['members'],first_wave=t['first_wave'],
            referred=hit('distinct_files'),heldout=hit('heldout_alias_rows'),method_logs=hit('log_alias_objects'),
            same_old_source=hit('exact_old_src'),same_reference_source=hit('exact_ref_src'),
            study=hit('study_selection_aliases'),prior_calibration=prior[g]['evaluator_calibrations'],
            authenticated_usage='unknown',authority='not_provided'))
    summary=dict(phase='P5.61',members=len(rows),groups=len(grouping),unknown=len(grouping),
        with_leads=sum(bool(x['referred'])for x in grouping),first_wave_leads=[i for i in ORDER if i in FIRST and
                int(checked[i]['distinct_files'])],searched=sum(stats['areas'].values()),unique_files=stats['unique_files'],
        hits_by_members={k:sum(int(r[k])>0 for r in rows)for k in keys},release_manifest_occurrences=len(sources),
        release_tree_matches=sum(int(d['same'])for d in sources),heldout_rows=sum(int(r['heldout_alias_rows'])for r in rows),
        approved=0,new_formal=0)
    return {'members.csv':table(rows),'inventory.json':encoded(stats),'overlap.csv':table(sources),
            'groups.csv':table(grouping),'summary.json':encoded(summary)}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--methods',type=Path)
    parser.add_argument('--create',action='store_true')
    arg=parser.parse_args()
    require(arg.methods or not arg.create,'method inventory required')
    if arg.methods:
        root=arg.methods.resolve()
        records=compare_roles(root,*inspect(root),arg.create)
    else:records=view(61,'members.csv'),view(61,'inventory.json'),view(61,'overlap.csv')
    save(61,render(*records),arg.create)
    print(view(61,'summary.json'))
