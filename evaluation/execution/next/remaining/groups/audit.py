"""Check grouped identities and research-use metadata. No executable source or log is read."""
import argparse
from collections import defaultdict, Counter
import csv
from hashlib import sha256
import io
from itertools import combinations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX = HERE.parents[2]
E = EX.parent
OLD = EX/'p5'
INDEX_PIN = 'f14e6f0dd7a501f9ed88dcbaf365d499ab0024b5c925dc0541c2dcc9c5b7bded'
EMPTY = sha256(b'').hexdigest()
ALL = {f'A-{j:03}' for j in range(1,121)}
KEYS = {
    'entries':'harness_entry', 'tests':'functional_test', 'patches':'reference_fix_patch',
    'reports':'miri_ub_report', 'logs':'raw_run_log', 'receipts':'audit_or_receipt',
    'fixed':'fixed_arm_raw_evidence', 'environment':'environment', 'archive':'source_archive',
    'manifest':'original_manifest'}
USAGE = ('miragent_or_baseline_runs','miragent_runs','miragent_or_baseline_executed',
         'miragent_baseline_executed','miragent_or_baseline_run','agent_run_performed',
         'agent_or_baseline_run_performed','model_or_baseline_run','rag_ingested',
         'repair_agent_rag_fewshot_ingestion')
POLICY = ('prompt_allowed','repair_agent_visibility','rag_visibility')
TRAIN = ('method_tuning','training_use','feedback_for_tuning','used_for_tuning',
         'used_for_training','used_for_finetuning','used_as_demonstration')

# Deliberately separate isolation decisions from scoring.
ADVICE = {
 'A-009': ('retain', '共用两端归档，缺陷族与登记的修复提交不同。', '同一工作树下分别审核两份行为要求，核对一项修复是否会影响另一项。'),
 'A-010': ('retain', '两个包、三个版本对。A-010 缺修复提交，另两条已知提交无交集。', '分开核实三个版本对的修复边界及依赖替换，不把工程变体加总为任务。'),
 'A-015': ('retain', '同一发行对的初始化和析构行为分属不同责任，已知提交无交集。', '核实两个候选的后置条件，防止同一输入的多个视图被重复计数。'),
 'A-025': ('version_review', '不同版本段，均缺已登记修复提交。共用部分审核附件，无法据此确认任务相同。', '按版本分别核实上游变更范围和必过场景，待确认是否为同一修复的版本迁移。'),
 'A-039': ('merge_review', '同一发布对、公告和修复提交，三题均缺入口。', '按原身份分别补入口，确认一份修复是否承担三个场景。保留三个编号，暂不拆分计分或合并。'),
 'A-061': ('split_tracks', 'A-078 为编译差分，A-061、094 为运行期。三个版本对、已登记提交无交集。', 'A-078 单列两个编译场景。另两项分别核对运行期行为与适用版本，保持整组隔离。'),
 'A-063': ('version_review', '两个版本段，A-063 缺登记修复提交。工程数量和日志数量不能决定任务数。', '先在各版本内归并重复视图，再核对跨版本修复责任和合法语义。'),
 'A-067': ('retain', '两份清单指向同一上游。包、发行对和缺陷族不同，两题均缺登记修复提交。', '保持跨批次同源隔离。分别核对两个客户端的接口契约和副作用。')}


def check(value, why):
    if not value:
        raise ValueError(why)


def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def index(p):
    rs=read(p)
    d={r['a_id']:r for r in rs}
    check(len(d)==len(rs) and set(d)==ALL,'case coverage')
    return d


def inventory():
    catalog=index(E/'data/recovered/cases.csv')
    source=index(OLD/'lineage/assignments.csv')
    tasks=index(OLD/'v1-candidate.1/tasks.csv')
    groups=defaultdict(list)
    for cid in sorted(ALL):
        t=tasks[cid]
        a=source[cid]
        check(a['isolation_group']==t['isolation_group'] and a['split_group']==t['split_group'] and
              a['track']==t['track']==catalog[cid]['track'] and
              t['case_id']==catalog[cid]['case_id'] and a['decision']=='暂缓'
              and t['decision']=='hold' and a['task_merge']=='not_approved' and
              a['method_tuning']=='unknown','identity or use changed')
        groups[a['isolation_group']].append(cid)
    many={k:v for k,v in groups.items() if len(v)>1}
    check(len(groups)==109 and set(many)==set(ADVICE) and sum(map(len,many.values()))==19,'group membership')
    return catalog,source,tasks,many


def all_keys(obj):
    if isinstance(obj,dict):
        for k,v in obj.items():
            yield k.lower(),v
            yield from all_keys(v)
    elif isinstance(obj,list):
        for item in obj:
            yield from all_keys(item)


def object_fields(kvs):
    flags=set()
    for name, val in kvs:
        if name in USAGE or name in TRAIN:
            if type(val) in (int,bool) and val>=0:
                flags.add(('run_' if name in USAGE else 'train_')+('yes' if val else 'no'))
            else:
                flags.add('ambiguous')
        elif name in POLICY and type(val) is bool:
            flags.add('access_permitted' if val else 'access_restricted')
        elif name=='no_actual_agent_prompt_or_rag_built' and val is True:
            flags.add('no_prompt_built')
        elif name=='llm_provenance' and isinstance(val,dict):
            flags.add('llm_context')
        elif name=='raw_model_review_retained' and val is True:
            flags.add('archived_review')
    return flags


def owner(kvs,ids,id_map):
    names={v for k,v in kvs if k=='case_id' and isinstance(v,str) and v}
    if len(ids)!=1 or len(names)!=1:
        return None
    cid=id_map.get(next(iter(names)))
    return cid if cid in ids else None


def unique_fields(pairs):
    d=dict(pairs)
    check(len(d)==len(pairs),'duplicate evidence field')
    return d


def inspect(private):
    catalog,source,tasks,many=inventory()
    scope={cid for members in many.values() for cid in members}
    raw={i:(private/'cases'/i/'index.json').read_bytes() for i in sorted(ALL)}
    digests={i:sha256(b).hexdigest() for i,b in raw.items()}
    check(sha256(json.dumps(digests,sort_keys=True).encode()).hexdigest()==INDEX_PIN,'index drift')
    objects=defaultdict(set)
    roles={}
    for cid,b in raw.items():
        item=json.loads(b,object_pairs_hook=unique_fields)
        check(all(item[k]==tasks[cid][k] for k in ('source_sha256','reference_sha256','case_id')),'case binding')
        role=defaultdict(set)
        for m in item['members']:
            h=m['sha256']
            if h==EMPTY:
                continue
            if 'audit_or_receipt' in m['roles'] and m['member'].lower().endswith('.json'):
                objects[h].add(cid)
            if cid in scope:
                for k,name in KEYS.items():
                    if name in m['roles']:
                        role[k].add(h)
        if cid not in scope:
            continue
        for k,field in [('entries','entry_hashes'),('tests','functional_hashes'),
                        ('reports','ub_log_hashes'),('fixed','fixed_arm_hashes')]:
            check(len(role[k])==int(catalog[cid][field]),'role count')
        for kind in ['view','lock']:
            role[kind]={r[kind+'_sha256'] for r in item['projects'] if r[kind+'_sha256'] not in ('',None,EMPTY)}
        roles[cid]=role
    id_map={r['case_id']:i for i,r in tasks.items()}
    counts={i:Counter() for i in ALL}
    totals=Counter()
    for digest,ids in sorted(objects.items()):
        check(len(digest)==64 and all(c in '0123456789abcdef' for c in digest),'object key')
        path=private/'objects'/digest[:2]/digest
        check(path.is_file() and not path.is_symlink() and path.stat().st_size<8000000,'audit metadata')
        body=path.read_bytes()
        check(sha256(body).hexdigest()==digest,'receipt drift')
        kvs=list(all_keys(json.loads(body,object_pairs_hook=unique_fields)))
        who=owner(kvs,ids,id_map)
        flags=object_fields(kvs)
        for cid in ids:
            counts[cid]['indexed']+=1
        if who is None:
            totals['unattributed']+=1
            totals.update('unattributed_'+k for k in flags)
        else:
            totals['attributed']+=1
            totals.update(flags)
            counts[who]['assigned']+=1
            counts[who].update(flags)
    check(len(objects)==1646,'scope of receipt scan')
    check(not any(totals[k] for k in ['run_yes','train_yes','unattributed_run_yes','unattributed_train_yes']),
          'revisit potential actual usage')
    overlap=[]
    for g,ids in sorted(many.items()):
        for i,j in combinations(ids,2):
            a,b=roles[i],roles[j]
            same={k:len(a[k]&b[k]) for k in list(KEYS)+['view','lock']}
            cross=len((a['entries'] & b['tests']) | (a['tests'] & b['entries']))
            state='compared' if a['entries'] and b['entries'] else 'missing_entry'
            overlap.append(dict(isolation_group=g,left=i,right=j,comparison=state,
                entry_vs_other_test=cross,**{'same_'+k:v for k,v in same.items()}))
    role_counts={i:{k:len(v[k]) for k in list(KEYS)+['view','lock']} for i,v in roles.items()}
    return dict(index_pin=INDEX_PIN,distinct_audit_objects=len(objects),object_counts=dict(totals),
                role_counts=role_counts,overlap=overlap,counts=counts)


def generate(evidence):
    catalog,source,tasks,many=inventory()
    check(evidence['index_pin']==INDEX_PIN and set(evidence['counts'])==ALL,'metadata index')
    lookup={(r['left'],r['right']):r for r in read(OLD/'lineage/pairs.csv')}
    scenarios=read(OLD/'v1-candidate.1/scenarios.csv')
    targets=Counter(r['a_id'] for r in scenarios if r['role'] in ('compile_target','target'))
    required={(a,b) for g in many.values() for a,b in combinations(g,2)}
    check(len(lookup)==len(evidence['overlap'])==len(required)==14 and set(lookup)==required,'pair scope')
    check(set((r['left'],r['right']) for r in evidence['overlap'])==required,'missing pair')
    pairs=[]
    for row in evidence['overlap']:
        lin=lookup[row['left'],row['right']]
        check(lin['isolation_group']==row['isolation_group'],'pair group mismatch')
        check(not any(row[c] for c in ['same_entries','same_tests','same_patches','same_view','same_lock',
                 'same_logs','same_reports','same_fixed','entry_vs_other_test']),'new material overlap')
        check((row['comparison']=='missing_entry')==(row['isolation_group']=='A-039'),'unknown scope')
        check((int(lin['shared_fix_commits'])>0)==(row['isolation_group']=='A-039'),'repair lineage')
        header=['isolation_group','left','right','comparison','entry_vs_other_test']
        header+=['same_'+k for k in list(KEYS)+['view','lock']]
        check(set(header)==set(row),'pair fields')
        stable={key:row[key] for key in header}
        pairs.append(dict(**stable,same_track=lin['same_track'],same_old=lin['same_old'],
                          same_reference=lin['same_reference'],shared_commits=lin['shared_fix_commits'],
                          shared_advisories=lin['shared_advisories'],approved_merge='no'))
    calibration=Counter(r['a_id'] for r in json.loads((EX/'p2/binding.json').read_bytes())['observations'])
    check(calibration=={'A-062':3,'A-074':3},'evaluator calibration scope')
    usages=[]
    for i,c in sorted(evidence['counts'].items()):
        get=lambda k:c.get(k,0)
        check(not get('train_yes') and not get('run_yes') and not get('ambiguous'),'review new use signal')
        check(get('indexed')>=get('assigned')>=max(get('llm_context'),get('run_no')),'use attribution')
        usages.append(dict(a_id=i,isolation_group=source[i]['isolation_group'],indexed_json=get('indexed'),
            uniquely_attributed_json=get('assigned'),negative_run_or_ingestion_statements=get('run_no'),
            context_provenance=get('llm_context'),archived_review=get('archived_review'),
            access_restricted=get('access_restricted'),access_permitted=get('access_permitted'),
            no_prompt_built=get('no_prompt_built'),evaluator_calibrations=calibration[i],
            method_tuning='unknown',cleared_for_evaluation='no'))
    counts=evidence['object_counts']
    check(sum(r['uniquely_attributed_json'] for r in usages)==counts['attributed'] and
          counts['attributed']+counts['unattributed']==evidence['distinct_audit_objects'],'receipt totals')
    cases=[]
    for group,ids in sorted(many.items()):
        action,why,next_step=ADVICE[group]
        for i in ids:
            details=evidence['role_counts'][i]
            r=catalog[i]
            check(details['entries']==int(r['entry_hashes']) and details['view']==int(r['project_views']),'case role drift')
            if details['entries']:
                finding=f"该题有 {details['entries']} 个非空入口摘要、{details['view']} 个工程视图。"
                if int(r['overlaps_entry']):
                    finding+=f"其中 {r['overlaps_entry']} 份控制与入口同摘要，不能作独立回归。"
            else:
                finding='该题尚无可比较的原始入口。'
            if targets[i]:
                finding+=f"候选版登记 {targets[i]} 个目标场景。"
            cases.append(dict(a_id=i,isolation_group=group,track=tasks[i]['track'],batch=tasks[i]['batch'],
                group_members=' '.join(ids),boundary_action=action,entry_digests=details['entries'],
                functional_digests=details['tests'],overlap_with_entry=int(r['overlaps_entry']),
                patch_digests=details['patches'],project_views=details['view'],prior_targets=targets[i],
                finding=finding+why,next_step=next_step,method_tuning='unknown',
                independent_scoring='not_approved',approved_merge='no',decision='hold'))
    references=sum(1 for r in usages if r['negative_run_or_ingestion_statements'])
    summary=dict(group_count=len(many),grouped_candidates=len(cases),
        cross_track_pairs=sum(r['same_track']=='0' for r in pairs),
        paired_comparisons=len(pairs),with_entry_both=sum(r['comparison']=='compared' for r in pairs),
        distinct_audit_objects=evidence['distinct_audit_objects'],usage_scope=120,
        attributed_json=counts['attributed'],unattributed_json=counts['unattributed'],
        negative_run_or_ingestion_cases=references,context_cases=sum(bool(r['context_provenance']) for r in usages),
        unknown_method_tuning=len(usages),task_merge_approvals=0,independent_scoring_approvals=0)
    return {'cases.csv':cases,'comparisons.csv':pairs,'usage.csv':usages,'summary.json':summary}


def render(rows):
    if isinstance(rows,dict):
        return (json.dumps(rows,indent=2,sort_keys=True)+'\n').encode()
    stream=io.StringIO(newline='')
    w=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue().encode('utf-8-sig')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path,help='Verify original metadata under the evaluator case and object store')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    check(not args.create or args.private,'source required for first build')
    snapshot=HERE/'metadata.json'
    evidence=inspect(args.private) if args.private else json.loads(snapshot.read_bytes())
    check(sha256(render(evidence)).hexdigest()=='df8dcd0bfafd6655b76a01ab52b8723a9a95f2b84dd91cc34d7b1143f835fbed','metadata snapshot drift')
    outputs=generate(evidence)
    for name,rows in {'metadata.json':evidence,**outputs}.items():
        raw=render(rows)
        if args.create:
            with (HERE/name).open('xb') as f:f.write(raw)
        check((HERE/name).read_bytes()==raw,name+' drift')
    print('8 groups / 19 IDs / 14 pairs. Method-use metadata checked across 120 candidates.')


if __name__=='__main__':
    main()
