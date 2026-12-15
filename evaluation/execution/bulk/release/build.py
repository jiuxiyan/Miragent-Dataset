"""Build or validate v1-candidate.4. This cutoff has no authenticated approvals."""
import argparse
import sys
from collections import Counter,defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
B=HERE.parent
sys.path[:0]=[str(B),str(B/'reconcile')]
from reconcile.review import acquire, report_files, TRACKS, DATE
from ledger import EX, V3, BASE, build
from interim import current
from common import IDS, keyed, load, require, sha, table, encoded, compare, fingerprint

VERSION='v1-candidate.4'
OUT=B/VERSION
E=EX.parent


def validate_sources():
    src=load(HERE/'source.json')
    require(src['baseline']==BASE and src['version']==VERSION and len(src['sha256'])>50,'source identity')
    for name,h in src['sha256'].items():
        p=E/name
        require(E in p.parents and p.resolve()==p and OUT not in p.parents
                and p.is_file() and sha(p.read_bytes())==h,'input drift '+name)
    return src


def release(private=False):
    src=validate_sources()
    compare(build(24))
    compare(current())
    compare(report_files(private))
    tasks,scenes,pre,proof,notes=acquire()
    prior=keyed(V3/'tasks.csv',ids=IDS)
    source=keyed(E/'data/endpoints.csv',ids=IDS)
    queue=keyed(B/'queue.csv',ids=IDS)
    oldg=keyed(V3/'gates.csv',ids=IDS)
    ledger=keyed(B/'STATUS.csv',ids=IDS)
    check=keyed(pre['rows'],ids=IDS)
    private_receipt=load(B/'private_check/receipt.json')
    require(private_receipt['index_set_sha256']==pre['index_sha256'] and
            private_receipt['reconstructed_indexes_equal']==len(IDS) and
            private_receipt['result']=='matched', 'receipt not bound to index set')
    by=defaultdict(list)
    for x in scenes:
        require(x['scoring']=='no' and not x['task_id'], 'unapproved scene')
        by[x['a_id']].append(x)
    pilot=load(EX/'admission/review/configurations.csv')
    proposed=defaultdict(list)
    for rec in pilot:
        proposed[rec['scenario_id']].append(rec['configuration'])
    configured=[]
    for s in sorted(scenes,key=lambda r:r['scenario_id']):
        sid=s['scenario_id']
        # A compound historical environment label must not be split into independent profiles.
        for profile in proposed.get(sid,['']):
            configured.append(dict(a_id=s['a_id'],scenario_id=sid,role=s['role'],
                              observation_scope=s['configurations'],proposed=profile,
                              required='no',scoring='no',evidence=s['evidence']))
    require(sorted([x['scenario_id'],x['proposed']] for x in configured if x['proposed'])==
            proof['proposed_pairs'] and proof['required_pairs']==0,'profile mismatch')
    disputed={'A-024':'历史判据变化','A-036':'接口等价性与回归分歧','A-074':'派生场景范围',
              'A-089':'阶段与退出状态归属','A-068':'参考端诊断未决','A-082':'历史合法检查适用范围'}
    r24=load(B/'q7/review_024.json')
    require(r24['expectation_mismatches']==1 and r24['recorded_expectation_changed'] and
            not r24['recorded_outcome_changed'],'revisit historical control')
    held,decisions,delta,gates=[],[],[],[]
    triples=[]
    for t in tasks:
        i=t['a_id']
        r=queue[i]
        d=check[i]
        f=dict(notes[i])
        if i=='A-024':
            f['finding']+=' 52 条历史记录中有一组相同作业的预期发生变化，仍有判据争议。'
            f['next_step']+=' 独立核定变更前后的预期，参见 bulk/q7/review_024.json。'
        q=ledger[i]
        require(all(t[k]==source[i][k] for k in ('case_id','source_sha256','reference_sha256',
            'version','reference_endpoint','crate')) and t['decision']==d['decision']=='hold'
            and not d['signed'] and not t['review_digest'] and not t['task_id'],'identity or decision '+i)
        new=[x for x in by[i] if x['origin'] in ('p516_history','p517_history','p518_history')]
        count=sum(x['role'] in ('target','compile_target') for x in by[i])
        if count and r['public_pair']=='1' and r['private_observation']=='matched':
            triples.append(i)
        require(len(new)==int(t['known_scenarios'])-int(prior[i]['known_scenarios']), 'delta '+i)
        delta.append(dict(a_id=i,track=t['track'],batch=r['batch'],previous_status=prior[i]['status'],
                          status=t['status'],historical_targets_added=len(new),known_targets=count,
                          added_ids=' '.join(x['scenario_id'] for x in new),
                          evidence='bulk/'+q['evidence'],previous_decision=prior[i]['decision'],decision=d['decision']))
        decisions.append(dict(a_id=i,track=t['track'],isolation_group=t['isolation_group'],
                     use=d['usage'],technical='incomplete',ready='no',handoff='none',signed='no',
                     decision=d['decision'],task_id='',decision_digest='',open_review=disputed.get(i,'')))
        held.append(dict(a_id=i,track=t['track'],status=t['status'],reason=f['primary_gap'],
                         next_step=f['next_step'],evidence='bulk/'+q['evidence']))
        old=oldg[i]
        # Retain legacy wording only as an explicitly versioned source.
        gates.append(dict(a_id=i,g1_scope='任务边界待确认。'+f['checked'],
             g2_visibility=old['g2_visibility'],g3_pair='已登记目标 %d 项，本轮补认 %d 项。未通过完整同配置核验。'%(count,len(new)),
             g4_behavior='匹配公开对照 %s，私有观察 %s，补充价值未签认。'%(
                 '有' if r['public_pair']=='1' else '无',r['private_observation'] or '未登记'),
             g5_binding='无经审核的单题变更与实际读取源码的完整绑定。',
             g6_approval='组用途未知，未签认。',checked_result=f['finding'],primary_gap=f['primary_gap'],
             next_step=f['next_step'],signoff='none',decision='hold',prior='admission/v1-candidate.3/gates.csv#'+i,
             evidence='bulk/'+q['evidence'],use='bulk/history/evidence.csv#'+i))
    added=sum(x['historical_targets_added'] for x in delta)
    require(added>0 and len(scenes)==83+added and proof['scenarios']==len(scenes),'no substantive increment')
    tracks={}
    for track in TRACKS:
        part=[x for x in tasks if x['track']==track]
        require(sorted(x['a_id'] for x in part)==proof['unapproved'][track] and not proof['scored_by_track'][track],
                'track reconciliation')
        tracks[track]=dict(candidates=len(part),status=dict(Counter(t['status'] for t in part)),
            ready=0,submitted=0,returned=0,signed=0,admitted=0,freezable=0,frozen=0,admitted_minus_frozen=0,
            official_denominator=None,repair_rate=None)
    summary=dict(version=VERSION,previous_version='v1-candidate.3',cutoff_date=DATE,scope=pre['scope'],
           plan_commit=BASE,source_manifest_sha256=sha((HERE/'source.json').read_bytes()),
           state='candidate_only',cases=len(tasks),groups=proof['groups'],tracks=tracks,
           status=dict(Counter(x['status'] for x in tasks)),decisions=dict(Counter(x['decision'] for x in decisions)),
           new_scenarios=added,new_target_case_count=sum(bool(x['historical_targets_added']) for x in delta),
           additions_by_batch=proof['additions'],identified_scenarios=len(scenes),
           scenario_roles=dict(Counter(x['role'] for x in scenes)),cases_with_scenarios=sum(bool(v) for v in by.values()),
           with_targets=sum(bool(x['known_targets']) for x in delta),with_target_and_matched_controls=triples,
           change_status=[x['a_id'] for x in delta if x['status']!=x['previous_status']],
           proposed_configuration_pairs=len(pilot),required_pairs=0,unknown_usage_groups=109,
           ready=0,submitted=0,signed=0,scored_tasks=0,freezable=0,frozen=False,frozen_tasks=0,
           goal=30,gap_to_goal=30,stretch_goal=40,official_denominator=None,repair_rate=None,
           new_target_executions=0,method_runs=0,private_index_set=pre['index_sha256'],catalog_sha256=pre['catalog_sha256'])
    products={OUT/(name+'.csv'):table(rows) for name,rows in
        [('tasks',tasks),('scenarios',scenes),('configurations',configured),('gates',gates),
         ('decisions',decisions),('held',held),('changes',delta)]}
    for name,cols in [('scored','task_id track isolation_group members objective_digest required'),
                      ('merged','a_id task_id track isolation_group review_digest'),
                      ('development','a_id track reason_digest review_digest'),
                      ('excluded','a_id track reason_digest review_digest')]:
        products[OUT/(name+'.csv')]=table([],cols.split())
    products[OUT/'summary.json']=encoded(summary)
    products[OUT/'independent.json']=encoded(proof)
    products[OUT/'bias.json']=encoded(load(B/'reconcile/bias.json'))
    products[OUT/'batches.csv']=(B/'reconcile/batches.csv').read_bytes()
    return products


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    args=p.parse_args()
    products=release(args.private)
    compare(products,args.create)
    print(VERSION,len(products),'files. 120 unsigned holds. No official denominator.')
