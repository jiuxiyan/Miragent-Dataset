"""Disambiguate prior evaluations by archival role. Retain no payload, model output, alias or raw path in public tables."""
from register import *
from origin_links import history,aliases
from datetime import datetime
import math

LINKS=keyed(view(61,'members.csv'),ids=IDS)
FOCUS=[i for i in PLAN if int(LINKS[i]['heldout_alias_rows'])and int(LINKS[i]['log_alias_objects'])]
SCORES={'composite_score','structural_score'}
DIMS={'cve_id','cwe','api_score','composite_score','fix_succeeded','judge_score',
      'semantically_preserved','structural_score','trivialization_score'}
def projection_match(brief,detail):
    require(set(brief)&set(detail)==DIMS,'unexpected field set')
    changed=[]
    for key in sorted(DIMS):
        x,y=brief[key],detail[key]
        if x==y and type(x)==type(y):continue
        require(key in SCORES and type(x)in (int,float)and type(y)in (int,float)
                and math.isfinite(x)and math.isfinite(y)and x==round(y,3),'not explained by three decimal places')
        changed.append(key)
    return changed

def role_inputs(root):
    src=history()
    ids={}
    records=load(root/'heldout_eval_private_cve/manifests/cve_dataset_manifest_v1.json')['cases']
    index={}
    for i in FOCUS:
        elig=[v['case_id']for v in records if v['case_id'].casefold()in aliases(src[i])]
        require(len(elig)==int(LINKS[i]['heldout_alias_rows'])and eligible_unique(elig,set(ids)),'old identity conflict')
        for k in elig:ids[k]=i
        refs=load(DATA/'method-links'/(i+'.json'))['method_overlaps']
        require(fingerprint(refs)==LINKS[i]['scoped_hits'],'unbound history')
        for e in refs:
            key=e['ref']
            if e['area']not in {'runs','base'}or not key.endswith('.json'):continue
            if key in index:require(index[key]==e['digest'],'historical path conflict')
            index[key]=e['digest']
    require(len(ids)==6,'changed heldout scope')
    docs={}
    for locator,h in sorted(index.items()):
        f=root/locator
        require(root in f.parents and sha(original_bytes(f))==h,'older file changed')
        if Path(locator).parts[0]in ('cve_v2_rerun_results','semantic_eval_results','Miragent-artifact-anonymous'):
            docs[Path(locator)]=load(f)
    return ids,docs

def eligible_unique(keys,seen):
    return len(keys)==len(set(keys))and not seen.intersection(keys)

def inspect(root):
    ids,docs=role_inputs(root)
    sem=[];run=[];totals=defaultdict(Counter)
    copies=defaultdict(set)
    tested=defaultdict(set)
    quoted=set();claimed=set()
    configs=set();models=set();pairs=set()
    grouped=defaultdict(set)
    for file,d in docs.items():
        if file.parts[0]=='semantic_eval_results'and 'cases'in d:
            rows=keyed(d['cases'],'cve_id')
            require(set(ids)<=set(rows) and len(rows)==d['total'],'old semantic list')
            batch_sem=[]
            for k,i in ids.items():
                selected=[(q,b)for q,b in docs.items()if file.parent in q.parents and b.get('cve_id')==k]
                require(len(selected)==1,'semantic member ambiguity')
                path,piece=selected[0]
                require(path not in quoted,'semantic row counted twice')
                quoted.add(path)
                delta=projection_match(rows[k],piece)
                s=totals[i]
                copies[i].add(fingerprint(piece))
                s['paired']+=1
                s['rounded']+=int(bool(delta))
                s['aligned']+=int(not delta)
                s['has_judge']+=int(isinstance(piece['judge_result'],dict))
                require(isinstance(piece['judge_result'],dict)==(piece['duration_s']>0),'judge field inconsistency')
                for key in delta:s[key+'_rounded']+=1
                batch_sem.append((i,rows[k],fingerprint(piece)))
            sem.append(fingerprint(batch_sem))
        if 'results'not in d:continue
        by_id=keyed(d['results'],'cve_id')
        require(len(by_id)==d['total_cves'] and d['model']and d['config'],'unscoped record')
        date=datetime.strptime(d['timestamp'],'%Y%m%d_%H%M%S')
        pair=fingerprint([d['model'],d['config']])
        configs.add(fingerprint(d['config']))
        models.add(fingerprint(d['model']))
        pairs.add(pair)
        ix=len(run)+1
        a=Counter()
        members=[]
        for k in sorted(set(ids)&set(by_id)):
            i=ids[k];r=by_id[k]
            require(date.date()<datetime.strptime(batch(i)[1:9],'%Y%m%d').date(),'date may need reassessment')
            members.append(i)
            a['rows']+=1
            s=totals[i]
            s['rows']+=1
            group=grouped[i]
            group.add(ix)
            skip=r['final_status']=='skipped'
            require(type(r['iterations'])is int and r['iterations']>=0 and r['elapsed_seconds']>=0
                and skip==(r['elapsed_seconds']==0)and not(skip and r['iterations']),'incomplete status')
            state='skipped'if skip else 'iterations'if r['iterations']>0 else 'no_iteration'
            s[state]+=1
            a[state]+=1
            if not skip:tested[i].add(k)
            singles=[(p,v)for p,v in docs.items()if file.parent in p.parents and v.get('cve_id')==k]
            if singles:
                require(len(singles)==1,'ambiguous archived detail')
                p,v=singles[0]
                require(set(r)<=set(v),'short standalone record')
                when=datetime.fromisoformat(v['timestamp'])
                if when>date:
                    # A later record in a shared folder is not evidence for the earlier aggregate.
                    require(any(f!=file and f.parent==file.parent and 'results'in q and
                         datetime.strptime(q['timestamp'],'%Y%m%d_%H%M%S')>=when and
                         any(all(u.get(field)==v[field]for field in r)for u in q['results'])for f,q in docs.items()),
                         'unexplained later record')
                    comparison='later_detail'
                else:
                    require(p not in claimed,'duplicate use of standalone record')
                    claimed.add(p)
                    diff={field for field in r if r[field]!=v[field]}
                    comparison='aligned_detail'if not diff else 'method_field_diff' if diff=={'fix_strategy'}else 'other_diff'
                a[comparison]+=1;s[comparison]+=1
        require(members,'unrelated historical summary')
        run.append(dict(number=ix,record_date=date.strftime('%Y-%m-%d'),members=' '.join(sorted(members)),
           paired_rows=a['rows'],iterations=a['iterations'],no_iteration=a['no_iteration'],skipped=a['skipped'],
           aligned_detail=a['aligned_detail'],method_field_diff=a['method_field_diff'],later_detail=a['later_detail'],
           other_diff=a['other_diff'],metadata=fingerprint([d['timestamp'],pair,sorted(members)])))
    require(quoted=={p for p,d in docs.items()if p.parts[0]=='semantic_eval_results'and 'cve_id'in d}and
            claimed=={p for p,d in docs.items()if p.parts[0]=='cve_v2_rerun_results'and 'cve_id'in d},
            'unmatched historic file')
    rows=[]
    for i in FOCUS:
        v=totals[i]
        rows.append(dict(a_id=i,group=BASE[i]['group'],a120_batch=batch(i),old_identities=sum(u==i for u in ids.values()),
            timed_historical_identities=len(tested[i]),old_run_summaries=len(grouped[i]),
            **{k:v[k]for k in ('rows','iterations','skipped','no_iteration','aligned_detail','method_field_diff',
                'later_detail','other_diff','paired','aligned','rounded','has_judge','composite_score_rounded',
                'structural_score_rounded')},semantic_objects=len(copies[i]),usage='unknown',approved=0))
    evidence=dict(historical_summaries=len(run),model_tags=len(models),configuration_tags=len(configs),model_config_pairs=len(pairs),
       distinct_standalone_details=len(claimed),semantic_tables=len(sem),semantic_entries=len(quoted),
       semantic_index=fingerprint(sem))
    return rows,run,evidence

def render(rows,run,info):
    by=keyed(rows,ids=FOCUS)
    require(len(FOCUS)==5 and len(run)==info['historical_summaries']==6 and
        [int(x['number'])for x in run]==list(range(1,7))and info['semantic_tables']==18 and
        re.fullmatch('[a-f0-9]{64}',info['semantic_index']),'different earlier data')
    total=lambda data,k:sum(int(x[k])for x in data)
    for d in run:
        require(set(d['members'].split())<=set(FOCUS)and len(d['members'].split())==int(d['paired_rows'])==
            sum(int(d[k])for k in ('iterations','no_iteration','skipped'))and
            all(datetime.strptime(d['record_date'],'%Y-%m-%d')<datetime.strptime(batch(i)[1:9],'%Y%m%d')
               for i in d['members'].split()),'run mapping')
    for i,t in by.items():
        n=lambda k:int(t[k])
        require(t['group']==BASE[i]['group'] and t['a120_batch']==batch(i) and
              n('old_identities')==int(LINKS[i]['heldout_alias_rows'])==n('timed_historical_identities')
              and n('rows')==sum(r['members'].split().count(i)for r in run)==n('iterations')+n('skipped')+n('no_iteration')
              and n('old_run_summaries')==sum(i in r['members'].split()for r in run) and
              n('paired')==n('old_identities')*info['semantic_tables']==n('aligned')+n('rounded') and
              n('has_judge')<=n('paired')and 0<n('semantic_objects')<=n('paired')and
              n('rounded')==n('structural_score_rounded')>=n('composite_score_rounded')
              and t['usage']=='unknown'and not n('approved'),'old workflow recheck')
    keys=['iterations','skipped','no_iteration','method_field_diff','aligned_detail','later_detail','other_diff']
    require(all(total(rows,k)==total(run,k)for k in keys)and
            total(rows,'aligned_detail')+total(rows,'method_field_diff')+total(rows,'other_diff')==info['distinct_standalone_details']
            and total(rows,'paired')==info['semantic_entries']and total(rows,'rows')==total(run,'paired_rows'),'aggregate mismatch')
    facts=dict(phase='P5.65',cases=len(FOCUS),old_identities=total(rows,'old_identities'),members=FOCUS,
        volumes={k:total(rows,k)for k in ['rows',*keys,'paired','aligned','rounded','semantic_objects','has_judge']},
        first_date=min(v['record_date']for v in run),last_date=max(v['record_date']for v in run),
        a120_batches=sorted({batch(i)for i in FOCUS}),new_runs=0,usage_authenticated=0,newly_approved=0)
    return {'roles.csv':table(rows),'runs.csv':table(run),'source-summary.json':encoded(info),'summary.json':encoded(facts)}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--methods',type=Path)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.methods,'controlled sources needed')
    source=inspect(a.methods.resolve())if a.methods else(view(65,'roles.csv'),view(65,'runs.csv'),view(65,'source-summary.json'))
    save(65,render(*source),a.create)
    print(view(65,'summary.json'))
