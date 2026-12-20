"""Cross-check existing benign observations and distinguish pilot configurations from release observations."""
from core import *
from itertools import product
import argparse

def pilot_controls():
    result={}
    for i in ('A-062','A-074'):
        per=[]
        for tag in ['runtime-1','runtime-2']:
            p=load(PRIVATE/tag/'redacted.json')
            runs=[x for x in p['rows'] if x['a_id']==i]
            require(p['target_runs']==p['method_patch_runs']==0 and
                p['scope']=='release_maintenance_legal_only' and all(x['matched'] is True for x in runs),
                'changed pilot behavior')
            keys={(r['profile'],r['arm'],r['scenario_id']) for r in runs}
            ids={s['scenario_id'] for s in load(MAC/'scope.csv') if s['a_id']==i and s['pilot_configs']
                     and s['role'] in ('legal_control','private_regression')}
            require(len(runs)==12 and len(ids)==2 and
                    keys==set(product(['dev','release'],['old','reference','maintenance'],ids)),
                    'pilot context is incomplete')
            per.append(sorted((r['profile'],r['arm'],r['scenario_id'],r['client_sha256'],
                r['archive_sha256'],r['compiled_tree_sha256'],r['dependency_graph_sha256'],
                r['environment_sha256'],r['check_inputs_sha256'],r['miri_inputs_sha256']) for r in runs))
        require(per[0]==per[1] and len({r[3] for r in per[0]})==2,'pilot observations do not align')
        result[i]=dict(records=sum(map(len,per)),clients=fingerprint(sorted({r[3] for r in per[0]})),
                       technical_inputs=fingerprint(per),target_records=0)
    return result

def assess(phase,pilot):
    scope=load(MAC/'scope.csv')
    scope_id=keyed(scope,'scenario_id')
    profile=load(EX/'admission/review/configurations.csv')
    require(all(r['role']==scope_id[r['scenario_id']]['role'] for r in profile),'wrong role')
    B=MAC/'batches'
    primary=[x for f in sorted(B.glob('P5.*/observations.csv')) for x in load(f)]
    extra=[x for f in sorted(B.glob('P5.*/original.csv'))+[B/'P5.36/late.csv',B/'P5.36/alternative-records.csv'] for x in load(f)]
    evidence=keyed(OUT/'P5.41/runtime.csv')
    change=keyed(OUT/f'P5.{phase}/changes.csv')
    entries=keyed(MAC/'provenance/entries.csv',ids=IDS)
    review=keyed(MAC/'provenance/review.csv',ids=IDS)
    rows=[]
    for i in members(phase):
        v=OLD[i]
        s=ROSTER[i]
        target=[r for r in scope if r['a_id']==i and r['role']=='target']
        expected_pairs=sum(1 for x in profile if x['a_id']==i and x['role']=='target')
        obs=[r for r in primary if r['a_id']==i]
        alt=[r for r in extra if r['a_id']==i]
        require(v['technical']=='False' and v['visibility']!='hold' and review[i]['released_to_model']=='False'
            and v['compiler_old']==v['compiler_reference']=='source_verified' and
            v['adapted']==v['narrow']==v['disagreement_or_diagnostic']=='False' and
            min(int(v[x]) for x in ['declared_old_locks','declared_reference_locks'])>0 and
            all(v[k] in ('matched','pilot_matched') for k in ['new_primary_public','new_primary_private']),
            'not a priority case')
        require(len(obs)==(0 if i=='A-062' else 8) and len(alt)==int(v['additional_locked_observations']),'missing normal receipts')
        for part in [obs,alt]:
            if not part:continue
            require(len(part)==8 and all(x['compile']==x['miri']=='pass' for x in part)
                and len({x['run'] for x in part})==2 and len({x['client_sha256'] for x in part})==2 and
                {(r['run'],r['side'],r['role']) for r in part}==set(product({x['run'] for x in part},
                    ['old','reference'],['public','private'])), 'unpaired normal observations')
            for role in ['public','private']:
                require(len({(r['client_sha256'],r['stdout_sha256']) for r in part if r['role']==role})==1,
                        'role or output changed')
        rerun='n/a'
        if alt:
            unique=lambda a:{(r['role'],r['client_sha256'],r['stdout_sha256']) for r in a}
            rerun='matched' if unique(obs)==unique(alt) else 'separate'
        lead=change[i]
        require(int(entries[i]['common_entries'])==int(v['common_entries']),'entry conflict')
        action='核同配置逐项两端目标回执' if target else '原材料没有已登记目标，须先核目标归属与逐次回执'
        if i=='A-057':action='无共同入口摘要，先核两端实际使用的工程与入口'
        if i in ('A-062','A-074'):action='核 2 个主场景各自两项配置的成对回执，其他观察单列'
        change_need=('按单题核实际维护工作树与校准' if int(lead['both_read_files']) else
            '核发行提交与本题变更边界' if lead['declared_reference_vcs']=='exact' else '补可归属的维护记录及单题校准')
        rows.append(dict(a_id=i,batch=s['batch'],group=v['group'],source_batch=v['source_batch'],prior=v['prior_cohort'],
            original_entries=evidence[i]['original_entries'],shared_entries=v['common_entries'],
            historical_targets=len(target),historical_config_labels=sum(len(x['recorded_profiles'].split()) for x in target),
            pilot_target_pairs=expected_pairs,primary_normals=len(obs),supplementary_normals=len(alt),
            same_controls_and_outputs=rerun,pilot_normals=pilot.get(i,{}).get('records',0),
            both_read=lead['both_read_files'],review_status='withheld',technical='incomplete',
            G1_G2='单题独立性与可见边界待核' if v['linked_ids'] else '审阅副本待核定',
            G3=action,G4='核私有回归的独立价值和允许结果',G5=change_need,G6='组用途与独立签认待核',specific=v['next_action']))
    return rows

def render(phase,pilot):
    rows=assess(phase,pilot)
    summary=dict(cases=len(rows),registered=sum(r['historical_targets']>0 for r in rows),
        unregistered=sum(r['prior']=='unregistered' for r in rows),blocked=sum(OLD[r['a_id']]['v4']=='阻塞' for r in rows),
        **{k:sum(r[k] for r in rows) for k in ['primary_normals','supplementary_normals','pilot_normals','historical_targets',
                'pilot_target_pairs','historical_config_labels']},read_linked=sum(int(r['both_read'])>0 for r in rows),
        cross_checked=sum(r['same_controls_and_outputs']=='matched' for r in rows),complete=0,handed_off=0,approved=0,frozen=0)
    files={'priority.csv':table(rows),'priority.json':encoded(summary)}
    if phase==41:files['pilot-inputs.json']=encoded(pilot)
    return files

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--phase',type=int,choices=(41,42),required=True)
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    require(not args.create or args.private,'controlled pilot records required')
    data=pilot_controls() if args.private else load(OUT/'P5.41/pilot-inputs.json')
    if args.private and args.phase==42:
        require(data==load(OUT/'P5.41/pilot-inputs.json'),'pilot input drift')
    output(args.phase,render(args.phase,data),args.create)
    print(load(OUT/f'P5.{args.phase}/priority.json'))
