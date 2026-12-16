"""Append-only intake. Each promotion is a read-tested delta against its predecessor."""
import re, tempfile
from source_records import *
import reader
import field_probe
from register import baseline_report
import compile_bridge

BATCHES={4:'P5.68',30:'P5.69/b030',60:'P5.69/b060',90:'P5.70/b090',114:'P5.70/b114'}
TECH_ROWS=view(50,'checks.csv')
def technical(private):
    if private:
        active=keyed(baseline_report()['rows'],ids=IDS)
        require({i for i,r in active.items() if r['technical']}==SCORES,'changed technical eligibility')
        raw=compile_bridge.inspect(False)
        require(compile_bridge.render(raw)['checks.csv']==table(TECH_ROWS),'changed evidence')
    proof={}
    for i in sorted(SCORES):
        sr=[r for r in TECH_ROWS if r['a_id']==i]
        require(flag(PRIOR[i]['technical']) and PRIOR[i]['G3']=='verified_static' and
                PRIOR[i]['G5']=='verified_programmatically' and PREVIEWS[i]['release']=='withheld' and
                {r['role']for r in sr}=={'compile_target','legal_control','private_regression'} and
                all(all(int(r[s])==3 for s in [*SIDES,'maintenance'])and
                    r['projection_sha256']==PREVIEWS[i]['review_digest']and
                    flag(r['old_maintenance_lock_equal']) for r in sr),'incomplete evidence')
        proof[i]=dict(a_id=i,track='compile',isolation_group=PRIOR[i]['group'],
            scope='internal_technical',required=len(sr),targets=sum(r['role']=='compile_target'for r in sr),
            controls=sum(r['role']!='compile_target'for r in sr),archived_receipts=len(sr)*9,
            basis=fingerprint(sr),independent_approval=False,method_runs=0)
    return proof

def from_sealed(i,s):
    return {k:str(v) for k,v in field_probe.read_trial(i,s).items()}

def projection(i,s,q):
    p=PINS[i,s]
    exp=field_probe.shape(i,s)
    require(all(q[k]==str(v) for k,v in exp.items())and flag(q['loaded'])and
            reader.is_digest(q['receipt']) and p['offline_recheck']=='matched','incompatible trial')
    return dict(version=TASKS[i]['version' if s=='old' else 'reference_endpoint'],archive=q['archive'],
                source_tree=p['source_tree'],lock=p['lock_sha256'],graph=p['graph_sha256'],
                features=p['active_feature_digest'],pins=p['active_pin_digest'],
                active_dependencies=int(p['normal_build_registry']),environment=q['environment'],
                host=q['host'],mode=q['mode'],client=q['client'],expect=q['expect'],observed=q['observed'],
                at=q['at'],receipt=q['receipt'],outcome=q['outcome'],
                exit_code='timeout'if q['exit_code']=='timeout'else int(q['exit_code']),loaded=True,
                prior_build=COMPILER[i,s]['status'])

def assemble(i,src,pair,bases):
    require(flag(src['source_valid'])and src['reason']=='ok'and src['a_id']==i,'unbacked record')
    old=PRIOR[i]
    t=TASKS[i]
    tech=bases.get(i,{})
    obs={s:projection(i,s,pair[s])for s in SIDES}
    cls=reader.classification(obs)
    require(old['G6']=='unknown'and not flag(old['signed'])and old['G2_model_release']=='withheld','usage status')
    review=PREVIEWS.get(i,{})
    members=sorted(old['members'].split())
    tags=dict(usage_unknown=True,has_group_peers=len(members)>1,prior_method_link=int(old['method_link_files'])>0,
              prior_evaluation_link=i in RISK,behavior_review=i in BEHAVIOR,restricted_control=flag(old['narrowed_inputs']),
              incomplete_projection=not review,builder_only=src['source_kind']=='builder_only',
              no_runtime_target=old['registered_targets']=='0',primary_build_or_run_blocked=cls=='blocked',
              cross_environment_output=cls=='ordinary_difference',no_current_target_pair=not tech,
              output_not_run=obs['old']['mode']=='check')
    r=dict(a_id=i,case_id=t['case_id'],crate=t['crate'],track=t['track'],isolation_group=old['group'],
           group_members=members,collection=src['collection'],evidence=REGISTER[i]['evidence_basis'],
           source_kind=src['source_kind'],projects=int(src['original_projects']),unique_entries=int(src['unique_entries']),
           bound_entries=int(src['bound_entries']),entry_set=src['entry_set'],binding_set=src['binding_set'],
           index_digest=src['index_digest'],pair_digest=src['pair_digest'],historical_kind=old['history'],
           registered_targets=int(old['registered_targets'] or tech['targets']),
           visibility_digest=review.get('review_digest',''),review_files=int(review.get('files',0)),
           risks=sorted(k for k,v in tags.items() if v),usage='unknown',model_release='withheld',admitted=True,
           endpoints=obs,primary=cls,internal_technical=bool(tech),scoring_checks=tech.get('required',0),
           score_basis=tech.get('basis',''),independent_approval=False)
    r['row_sha256']=reader.mark(r)
    return reader.validate(r)

def previous(n):
    return [k for k in STEPS if k<n]

def blocks(n):
    return [ROOT/BATCHES[k] for k in STEPS if k<=n]

def admitted(n):
    return reader.read(b''.join(original_bytes(p/'additions.jsonl')for p in blocks(n)))

def rows_index(rows):
    return [dict(a_id=r['a_id'],case_id=r['case_id'],track=r['track'],isolation_group=r['isolation_group'],
          crate=r['crate'],old_version=r['endpoints']['old']['version'],
          reference_version=r['endpoints']['reference']['version'],source_kind=r['source_kind'],
          primary=r['primary'],admitted=r['admitted'],internal_technical=r['internal_technical'],
          independent_approval=r['independent_approval'],row_sha256=r['row_sha256'])for r in rows]

def delta(n,private):
    prior=previous(n)
    k=prior[-1]if prior else 0
    names=ordered()[k:n]
    require(names and len(names)==n-k,'invalid step')
    base=admitted(k) if k else []
    require([r['a_id']for r in base]==ordered()[:k],'changed preceding intake')
    parent=ROOT/BATCHES[k]/'checkpoint.json' if k else None
    if k:
        require(load(parent)['active_sha256']==sha(reader.jsonl(base)),'wrong parent release')
    folder=ROOT/BATCHES[n]
    sources=inventory()
    bases=technical(private and not k)
    if private:
        for i in names:
            rec,_=read_evidence(i)
            require({k:str(v)for k,v in rec.items()}==sources[i],'source changed '+i)
        observations=[from_sealed(i,s)for i in names for s in SIDES]
    else:
        observations=load(folder/'feedback.csv')
    require([(o['a_id'],o['side'])for o in observations]==[(i,s)for i in names for s in SIDES],
            'missing or duplicated feedback')
    refs={(r['a_id'],r['side']):r for r in observations}
    added=[assemble(i,sources[i],{s:refs[i,s]for s in SIDES},bases)for i in names]
    active=base+added
    raw=reader.jsonl(active)
    stats=reader.consume(raw)
    files={'feedback.csv':table(observations),'additions.jsonl':reader.jsonl(added),
           'active.csv':table(rows_index(active))}
    if not k:
        files['internal_technical.csv']=table([bases[i]for i in names])
    stats.update(scope=SCOPE,previous_checkpoint=sha(original_bytes(parent))if k else None,
                 active_sha256=sha(raw),added=len(names),removed=0,revised=0,net=n-k,
                 outstanding=len(IDS)-n,step=n,original_code_executions=0,method_runs=0,
                 files={filename:sha(raw) for filename,raw in files.items()})
    files['checkpoint.json']=encoded(stats)
    return files

def build(n,private=False,create=False):
    require(not create or private,'new data requires local evidence')
    folder=ROOT/BATCHES[n]
    byname=delta(n,private)
    if create:
        folder.parent.mkdir(parents=True,exist_ok=True)
        require(folder.resolve()==folder and not folder.exists()and not folder.is_symlink(),'existing checkpoint')
        with tempfile.TemporaryDirectory(dir=folder.parent)as tmp:
            store=Path(tmp)/'snapshot'
            compare({store/k:b for k,b in byname.items()},True)
            store.rename(folder)
    compare({folder/k:b for k,b in byname.items()})
    stats=load(folder/'checkpoint.json')
    require(reader.summary(admitted(n))=={k:stats[k] for k in reader.SUMMARY_FIELDS},'changed active data')
    return {k:stats[k]for k in ('data','added','loaded_endpoints','groups','ordinary_match','ordinary_difference',
                                 'check_pass','blocked','internal_technical','independent_approval')}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('step',type=int,choices=STEPS)
    a.add_argument('--private',action='store_true')
    a.add_argument('--create',action='store_true')
    opt=a.parse_args()
    for n in STEPS:
        if n<=opt.step:
            result=build(n,opt.private and (not opt.create or n==opt.step),opt.create and n==opt.step)
    print(result)
