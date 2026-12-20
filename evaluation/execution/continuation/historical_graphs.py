"""Match structured historical Cargo metadata to the previously recovered roots, never infer execution."""
from core import *
from functools import lru_cache
from pathlib import PurePosixPath
import argparse,json
from project_map import inspect_project,tomllib

L=OUT/'P5.44'

def historical():
    entry=defaultdict(set)
    for i in ROSTER:
        for m in original(i)['members']:
            if m['sha256']!=EMPTY and set(m['roles'])&{'raw_run_log','audit_or_receipt','fixed_arm_raw_evidence','builder_record'}:
                entry[m['sha256']].add(i)
    @lru_cache(None)
    def document(h):
        data=blob(h)
        if not data.lstrip().startswith(b'{') or b'"workspace_members"' not in data:return None
        try:d=json.loads(data)
        except (ValueError,UnicodeError):return None
        if not (isinstance(d,dict) and {'packages','resolve','workspace_members','workspace_root'}<=d.keys()
                and isinstance(d['resolve'],dict) and d['resolve'].get('root')):return None
        return d

    def candidate_roots(i):
        ix=original(i)
        names={(m['artifact_id'],m['member']):m['sha256']for m in ix['members']}
        known={}
        for (a,n),m in names.items():
            if PurePosixPath(n).name!='Cargo.toml':continue
            root=PurePosixPath(n).parent
            k=names.get((a,str(root/'Cargo.lock')))
            if not k:continue
            t=inspect_project(TASKS[i],blob(m),blob(k),root.as_posix())
            if t['layout']!='direct' or t['binding'] not in ('old','reference') or t['lock_state']!='linked':continue
            doc=tomllib.loads(blob(m).decode('utf-8-sig'))
            lock=tomllib.loads(blob(k).decode('utf-8-sig'))['package']
            known[m,k]=(t['binding'],doc,lock)
        return known

    rows=[]
    for i in members(44):
        t=TASKS[i]
        projects=candidate_roots(i)
        for h,owners in sorted(entry.items()):
            if i not in owners or len(owners)!=1:continue
            obj=document(h)
            if not obj:continue
            pk=keyed(obj['packages'],'id')
            nodes=keyed(obj['resolve']['nodes'],'id')
            rid=obj['resolve']['root']
            require(rid in obj['workspace_members'] and set(pk)==set(nodes) and rid in pk,'bad metadata')
            root=pk[rid]
            target=[pk[id_]for id_ in nodes[rid]['dependencies'] if pk[id_]['name']==t['crate']]
            if len(target)!=1:continue
            subject=target[0]
            version=subject['version']
            side=next((s for s,k in [('old','version'),('reference','reference_endpoint')] if version==t[k]),None)
            if not side:continue
            cwd=PurePosixPath(obj['workspace_root'])
            if PurePosixPath(root['manifest_path'])!=cwd/'Cargo.toml':continue
            candidates=set()
            same_edge=set()
            states=set()
            graph=sorted((p['name'],p['version'],p['source'] or '')for p in pk.values())
            for (manifest,lock),(recorded,doc,ps) in projects.items():
                if (side,root['name'],root['version'])!=(recorded,doc['package']['name'],doc['package']['version']):continue
                declared=sorted((p['name'],p['version'],p.get('source','')) for p in ps)
                if declared!=graph:continue
                candidates.add((manifest,lock))
                dependencies=doc.get('dependencies',{})
                spec=dependencies.get(t['crate'])
                if not isinstance(spec,dict):continue
                declared_features=sorted(spec.get('features',[]))
                direct=[dep for dep in root['dependencies'] if dep['name']==t['crate']]
                if len(direct)!=1:continue
                dep=direct[0]
                if (declared_features, spec.get('default-features',spec.get('default_features',True)))!=(
                     sorted(dep['features']),dep['uses_default_features']):continue
                same_edge.add((manifest,lock))
                states.add(fingerprint([root['name'],root['version'],declared,declared_features,dep['uses_default_features']]))
            rows.append(dict(a_id=i,side=side,object_sha256=h,packages=len(pk),
                root_and_package_matches=len(candidates),edge_matches=len(same_edge),
                signatures=len(states),candidates_sha256=fingerprint(sorted(same_edge)),historical_execution=False))
    return rows

def render(graphs):
    require(len(graphs)==len({r['object_sha256']for r in graphs}) and all(int(g['root_and_package_matches'])>=
             int(g['edge_matches'])>=int(g['signatures']) and str(g['historical_execution'])=='False' for g in graphs),
             'ambiguous historical metadata claims')
    contexts=keyed(L/'coverage.csv',ids=IDS)
    trials=keyed(L/'output-cases.csv')
    new_pairs=load(L/'locked-projects.csv')
    prior_labels=keyed(MAC/'provenance/entries.csv')
    metadata=keyed(OUT/'P5.41/runtime.csv')
    copies=keyed(OUT/'P5.43/effective-views.csv')
    views=load(MAC/'provenance/views.csv')
    rows=[]
    for i in members(44):
        c=contexts[i]
        q=OLD[i]
        trial=trials.get(i,{})
        pri=int(c['prior_extra_reference'])
        extra=int(c['reference_extra'])
        unseen=int(c['reference_unseen'])
        state=('both' if extra and pri else 'additional' if extra else 'prior' if pri else 'unbound')
        item=[r for r in graphs if r['a_id']==i]
        old_view=[r for r in views if r['a_id']==i]
        layout=' '.join(sorted({v['layout'] for v in old_view})) or 'builder'
        action=('核原始进程的实际工程、读取记录与任务边界' if (pri or extra) else
                '查内联工程实际声明与原参考端，对应行为范围另审' if layout=='inline' else
                '核构建器生成输入的版本与逐次记录' if layout=='builder' else
                '缺本题参考工程关联，补来源与进程记录')
        if i=='A-008':action='核历史特性与当前特性差异，保留旧端编译受阻及两端静态预期'
        if i=='A-059':action='锁根与工程包名差异待确认，不重命名原锁根'
        if i in ('A-073','A-117'):action='重建两端历史版本归属，现有正常结果只证明新工程'
        if i in ('A-061','A-048'):action='核原先的工作树和执行凭据，元数据图只证明选包关系'
        rows.append(dict(a_id=i,group=q['group'],batch=ROSTER[i]['batch'],prior=q['prior_cohort'],
            layout=layout,old_registered=q['declared_old_locks'],reference_registered=q['declared_reference_locks'],
            previous_reference_candidates=pri,same_relative_entry_reference=extra,
            distinct_total=pri+unseen,source=state,prior_control_rows=q['additional_locked_observations'],
            new_control_rows=sum(int(v['normal_rows']) for v in new_pairs if v['a_id']==i),
            new_normal=trial.get('rechecked','no_new_trial'),raw_logs=metadata[i]['logs'],
            unique_graphs=len(item),graph_with_root_and_edge=sum(int(r['edge_matches'])>0 for r in item),
            historical_record_rows=prior_labels[i]['explicit_p4_receipt_rows'],
            view_complete=i in copies,historical_execution='not_established',next_check=action,case_note=q['next_action']))
    summary=dict(cases=len(rows),source=dict(Counter(x['source'] for x in rows)),
        prior_candidates=sum(int(r['previous_reference_candidates'])>0 for r in rows),
        after_candidates=sum(int(r['distinct_total'])>0 for r in rows),
        candidate_views=sum(int(r['distinct_total']) for r in rows),
        normal_observations=sum(r['new_control_rows'] for r in rows),outcomes=dict(Counter(x['new_normal'] for x in rows)),
        historical_graphs=len(graphs),with_declared_edge=sum(int(v['edge_matches'])>0 for v in graphs),
        historical_execution_verified=0,new_technical=0,approved=0,frozen=0)
    return {'historical-graphs.csv':table(graphs),'projects.csv':table(rows),'summary.json':encoded(summary)}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'need original metadata')
    data=historical() if a.private else load(L/'historical-graphs.csv')
    output(44,render(data),a.create)
    print(load(L/'summary.json'))
