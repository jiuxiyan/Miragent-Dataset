"""P5.11. Read metadata only. Never execute a project, generate approval or ingest an example."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1]
HIST = EX/'next/remaining/groups'
spec = importlib.util.spec_from_file_location('usage_p54', HIST/'audit.py')
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
check, read, index, render = old.check, old.read, old.index, old.render
ROLES = {'harness_entry', 'functional_test', 'miri_ub_report', 'reference_fix_patch',
         'reference_fix_source', 'source_archive'}
POLICY = {'rag_visibility': 'limited', 'rag_or_fewshot_allowed': 'restricted',
          'few_shot_visibility': 'example_limit', 'rag_ingested': 'no_rag',
          'few_shot_ingested': 'no_examples'}
FIELDS = set(POLICY.values()) | {'collection_prompt', 'excluded', 'run_negative', 'no_build'}


def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=old.unique_fields)


def inspect(private, methods, tasks):
    # Revalidate the 120 private indexes, attribution, and legacy signal counts first.
    baseline = old.inspect(private)
    check(render(baseline) == (HIST/'metadata.json').read_bytes(), 'P5.4 raw audit mismatch')
    records, fingerprints = defaultdict(set), set()
    for cid, row in tasks.items():
        item = read_json(private/'cases'/cid/'index.json')
        check(all(item[k] == row[k] for k in ('case_id','source_sha256','reference_sha256')), 'archive mismatch')
        for m in item['members']:
            h = m['sha256']
            if h == old.EMPTY:
                continue
            if ROLES.intersection(m['roles']):
                fingerprints.add(h)
            if 'audit_or_receipt' in m['roles'] and m['member'].lower().endswith('.json'):
                records[h].add(cid)
    owners = {x['case_id']: i for i, x in tasks.items()}
    check(len(owners) == 120, 'duplicate case_id')
    flags = {cid: set() for cid in tasks}
    for digest, ids in records.items():
        raw = (private/'objects'/digest[:2]/digest).read_bytes()
        check(sha256(raw).hexdigest() == digest, 'object changed')
        fields = list(old.all_keys(json.loads(raw, object_pairs_hook=old.unique_fields)))
        cid = old.owner(fields, ids, owners)
        if not cid:
            continue
        for k, v in fields:
            if k == 'llm_provenance' and isinstance(v,dict) and v.get('prompt_version'):
                flags[cid].add('collection_prompt')
            if k in POLICY and v is False:
                flags[cid].add(POLICY[k])
            if k == 'evaluator_excluded_from_agent_rag_fewshot' and v is True:
                flags[cid].add('excluded')
            if k == 'no_actual_agent_prompt_or_rag_built' and v is True:
                flags[cid].add('no_build')
            if k in old.USAGE and k not in ('rag_ingested','repair_agent_rag_fewshot_ingestion') and type(v) in (bool,int) and not v:
                flags[cid].add('run_negative')
    # Only compare IDs and existing SHA-256s in historical method metadata.
    examples = []
    for base in (methods, methods/'Miragent-main'):
        manifests = list((base/'ub_example_library').rglob('metadata.json'))
        check(len(manifests) == 89, 'library scope changed')
        examples.append({a['sha256'] for f in manifests for a in read_json(f)['artifacts'].values()})
    check(examples[0] == examples[1] and len(examples[0]) == 267, 'library revisions differ')
    oracle = read_json(methods/'heldout_eval_private_cve/manifests/cve_dataset_manifest_v1.json')['cases']
    held = {a['sha256'] for x in oracle for a in x['files'].values() if isinstance(a,dict) and 'sha256' in a}
    check(not fingerprints.intersection(held | examples[0]), 'content intersection requires review')
    legacy = read(methods/'cve_dataset_audit/manifest.csv')
    chosen = read_json(methods/'experiments/contrastive_guidance_cve10_seed20260925/study_manifest.json')['selected_cves']
    check(not set(owners).intersection(chosen + [r['case_id'] for r in oracle] + [r['cve_id'] for r in legacy]), 'ID intersection')
    names = {x['project'] for x in legacy}
    versions = {(x['project'], x['local_crate_current_version']) for x in legacy}
    check(not any((t['crate'], t['version']) in versions for t in tasks.values()), 'source overlap needs review')
    return dict(flags={i: sorted(s) for i,s in flags.items()}, audit_objects=len(records),
                dataset_distinct_digests=len(fingerprints), example_distinct_digests=len(examples[0]),
                heldout_distinct_digests=len(held), heldout_cases=len(oracle), study_cases=len(chosen),
                historical_cases=len(legacy), name_only_ids=sum(t['crate'] in names for t in tasks.values()))


def build(snapshot,tasks):
    groups = read(EX/'bulk/group-review.csv')
    queue = index(EX/'bulk/queue.csv')
    old_use = index(HIST/'usage.csv')
    pilots = {r['a_id']:r for r in read(EX/'admission/scope/provenance/usage.csv')}
    scope = {r['a_id'] for f in ('compile','runtime') for r in read(EX/f'admission/{f}/cases.csv')}
    check(len(scope) == 4 and set(pilots) == scope, 'pilot scope')
    check(set(snapshot['flags']) == set(queue), 'metadata scope')
    check(len(groups) == len({r['isolation_group'] for r in groups}) == 109, 'group coverage')
    members = {g['isolation_group']:g['members'].split() for g in groups}
    check(Counter(i for grp in members.values() for i in grp) == Counter(queue.keys()), 'group membership')
    check(sum(len(g['members'].split()) for g in groups if g['usage_scope']=='主攻组') == 44, 'priority membership')
    lines = []
    for i,q in queue.items():
        t, u = tasks[i], old_use[i]
        check(t['isolation_group']==q['isolation_group']==u['isolation_group'] and i in members[q['isolation_group']], 'group drift')
        check(t['track']==q['track'] and q['method_tuning']==u['method_tuning']=='unknown','prior usage changed')
        if i in pilots:
            check(pilots[i]==u, 'pilot use changed')
        flags = set(snapshot['flags'][i])
        check(flags <= FIELDS and ('no_build' in flags) == (int(u['no_prompt_built'])>0),'usage flags changed')
        n = int(u['uniquely_attributed_json'])
        m = f"{u['indexed_json']} 份关联元数据中 {n} 份可唯一归属"
        if int(u['context_provenance']):
            m += '，有模型辅助采集或审阅记录'
        if 'run_negative' in flags:
            m += '，有当次未运行方法或基线的记录'
        cal = []
        if int(u['evaluator_calibrations']):
            cal.append(f"P2 评测器校准 {u['evaluator_calibrations']} 次")
        if i in scope:
            cal.append('P5.7 发行变更校验')
        prompt = '缺方法提示词变更记录'
        if 'collection_prompt' in flags:
            prompt = '采集或审阅留有提示版本，方法调整待核'
        if 'no_build' in flags:
            prompt = '有分项权限，当次未构建实际提示'
        retr = [word for k,word in [('limited','有检索可见性限制'),('restricted','有检索或示例使用限制'),
                ('excluded','评测材料列为隔离项'),('no_rag','当次未摄入检索库'),('no_examples','当次未摄入示例'),
                ('no_build','当次未构建检索材料')] if k in flags]
        basis = [f'next/remaining/groups/usage.csv#{i}',f'bulk/history/snapshot.json#{i}']
        if i in scope:
            basis.extend([f'admission/scope/provenance/usage.csv#{i}',f"admission/{t['track']}/cases.csv#{i}"])
        missing = '方法负责人核对提示、检索、选模与调优版本，独立复核人确认资格'
        if len(members[q['isolation_group']]) > 1:
            missing = '联查同组全部成员，' + missing
        if not n:
            missing = '补同题身份可核的历史台账，' + missing
        lines.append(dict(a_id=i,material=m,calibration='，'.join(cal) or '本范围无单题校准记录',
                          prompt=prompt,retrieval='，'.join(retr) or '缺检索与示例迭代记录',
                          selection='缺以本题选择模型的记录',tuning='unknown',basis=' '.join(basis),missing=missing))
    return lines


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path)
    p.add_argument('--methods',type=Path)
    p.add_argument('--create',action='store_true')
    args = p.parse_args()
    check(bool(args.private)==bool(args.methods) and (not args.create or args.private), 'both source paths required')
    tasks = index(EX/'admission/v1-candidate.3/tasks.csv')
    snapshot = inspect(args.private,args.methods,tasks) if args.private else read_json(HERE/'snapshot.json')
    check(sha256(render(snapshot)).hexdigest() == '5ef62947d8eec9be6dc9972092cbf07ba5075f0de8f58eceed7f3c5dd8e08e51',
          'usage snapshot changed, recheck affected groups')
    rows = build(snapshot,tasks)
    for name, data in [('snapshot.json',snapshot),('evidence.csv',rows)]:
        raw = render(data)
        if args.create:
            with (HERE/name).open('xb') as stream:
                stream.write(raw)
        check((HERE/name).read_bytes()==raw,name+' drift')
    print('120 IDs / 109 groups. Unknown use', sum(r['tuning']=='unknown' for r in rows))
    print(Counter(flag for values in snapshot['flags'].values() for flag in values))
