"""Reconcile the approved 33 queues and both tracks to an independently rebuilt cut."""
from register import *
from rolling import validate_destination
from obligations import obligations

def rebuild():
    r,files=live(V5.name)
    validate_destination(V5,files)
    return r

def coverage(universe,subsets,not_available):
    require(not_available<=universe and all(v<=universe for v in subsets.values()),'invalid coverage')
    res=[]
    for name,ids in subsets.items():
        for goal in (114,120):
            minimum=max(0,goal-len(universe-ids))
            can=len(ids-not_available)
            others=len(universe-ids-not_available)
            res.append(dict(cohort=name,goal=goal,cases=len(ids),minimum_ever_needed=minimum,
                         need_with_current_missing=max(0,goal-others),remaining_in_cohort=can,
                         unavailable=len(ids&not_available),max_total=others+can,possible_by_count=goal<=others+can))
    return res

def render(r):
    require(r==load(PRIOR/'double-build.json')and r['scope']==SCOPE and r['version']==V5.name and
        r['clean_builds']==2 and r['compared_files']==12 and r['version_digest']==sha((V5/'digests.json').read_bytes())
        and r['summary']==load(V5/'summary.json') and r['independent']==load(V5/'independent.json')
        and r['summary']['state']=='candidate_only' and not r['summary']['authorized_tasks']
        and not load(V5/'scored.csv') and not load(V5/'approved.csv')and not load(V5/'changes.csv'),
        'intake drift: re-evaluate current decisions separately')
    runtime=IDS-set(cohort(50))
    old=keyed(PRIOR/'status.zh.csv','原编号',ids=IDS)
    groups=keyed(view(49,'groups.csv'),'group',ids=set(GROUPS))
    tech=keyed(view(50,'compiled.csv'),ids=cohort(50))
    def join(name):return keyed([k for n in range(51,58)for k in view(n,name)],ids=runtime)
    ob=join('obligations.csv')
    rc=join('release-check.csv')
    full=keyed(view(56,'effective-views.csv'))
    unresolved=keyed(view(56,'remaining.csv'),ids=IDS-set(full))
    missing=set(view(57,'summary.json')['missing'])
    clarification=set(keyed(view(55,'review.csv')))
    require(missing==set(cohort(57))=={i for i in PLAN if BASE[i]['G1_entry']=='missing'}and
            clarification=={i for i in PLAN if BASE[i]['independent_clarification']=='True'},'incorrect holds')
    rows=[];cn=[]
    for i,v in PLAN.items():
        b=BASE[i];d=DEC[i];c=rc.get(i,{});m=ob.get(i,{})
        require(d['scope_sha256']==b['scope_at_cut']and d['isolation_group']==b['group']and
             (d['technical']=='True')==(i in tech) and d['signed']==d['ready']=='False' and d['decision']=='hold'and
             d['handoff']=='none' and d['usage']==groups[b['group']]['usage']=='unknown','different intake row')
        if i in runtime:
            require(all(m[k]==str(x)for k,x in obligations(i).items())and m['scope_at_cut']==d['scope_sha256']and
                m['G3']=='no_current_receipts'and m['G5']=='not_calibrated' and c['calibrated']=='False' and
                c['archival_scope']==m['release_match']and c['read_on_both']==m['read_pairs'],'technical evidence drift')
        else:require(tech[i]['technically_complete']=='True','packet changed')
        view_origin=full[i]['provenance']if i in full else 'incomplete'
        files=int(full[i]['files'])if i in full else 0
        holds=int(unresolved[i]['remaining'])if i in unresolved else 0
        row=dict(a_id=i,track=b['track'],phase=v['主阶段'],batch=state(i),group=b['group'],members=b['group_members'],
          source=batch(i),original_status=b['original_status'],history=b['prior_cohort'],G1=b['G1_entry'],
          review_copy=view_origin,files=files,unresolved=holds,G2_model_release='withheld',
          G3=b['G3_target'],G4=b['G4_review'],G5=b['G5_change'],G6=d['usage'],
          read_evidence=b['read_evidence'],registered_targets=m.get('historical_targets',''),
          minimum_target_pairs=m.get('minimum_target_pairs',''),minimum_control_pairs=
             int(m['minimum_public_pairs'])+int(m['minimum_private_pairs'])if m else '',
          release_scope=c.get('archival_scope','compile_packet'),exact_files=c.get('exact_files',''),
          read_on_both=c.get('read_on_both',''),technical=d['technical'],ready=d['ready'],handoff=d['handoff'],
          signed=d['signed'],disposition=d['decision'],representative='',frozen=False,scope_at_cut=d['scope_sha256'])
        rows.append(row)
        names={'same_record_full':'一条登记记录覆盖全部 src 下 Rust 文件差异','partial':'局部文件对应',
             'no_exact':'未取得完整文件对应','compile_packet':'已纳入编译包'}
        zh=old[i].copy()
        zh.update({'后续重点':v['主批任务'],'本轮优先核查':ask(i),'责任角色':v['建议先办角色'],
          '主阶段':v['主阶段'],'批次':state(i),'证据索引':'accession/'+v['主阶段']+'/README.md',
          'G2 受控审阅副本':('本轮新增，未放行'if view_origin=='P5.56'else '沿用，未放行')if files else '不完整，未放行',
          '受控审阅文件数':files or '','剩余可见范围疑点':unresolved[i]['issues']if holds else '',
          '待核文件数':holds,'源码差异对应':names[row['release_scope']],'完整对应文件数':row['exact_files'],
          '对应文件两端均有读取记录':row['read_on_both'],'目标配对最低需求':row['minimum_target_pairs'],
          '两类对照配对最低需求':row['minimum_control_pairs'],'材料条件':v['恢复复核的材料条件']})
        cn.append(zh)
    counts={}
    for track,ts in r['summary']['track_counts'].items():
        sub=[k for k in rows if k['track']==track]
        require(len(sub)==ts['candidates']and sum(k['technical']=='True'for k in sub)==ts['technical'],'track tally')
        counts[track]=dict(**ts,complete_internal_views=sum(bool(k['files'])for k in sub),
            view_files=sum(k['files']for k in sub),missing_entry=sum(k['a_id']in missing for k in sub),
            remaining_files=sum(k['unresolved']for k in sub),confirmed_handoffs=sum(k['handoff']=='submitted'for k in sub))
    subsets=dict(original_blocked={i for i in PLAN if BASE[i]['original_status']=='阻塞'},
                 no_target={i for i in runtime if not int(ob[i]['historical_targets'])},
                 unregistered={i for i in PLAN if BASE[i]['prior_cohort']=='unregistered'},
                 review_missing=set(unresolved),behavior=clarification)
    minimum=coverage(IDS,subsets,missing)
    require([len(t)for t in subsets.values()]==[50,80,75,16,17]and len(IDS-missing)==114,'historical totals')
    batches=[]
    for k,s in SOURCES.items():
        ids=s['运行题编号'].split()
        f=lambda field:sum(int(ob[i][field])for i in ids)
        batches.append(dict(source=k,wave=s['办理顺序'],members=' '.join(ids),cases=len(ids),
          entry_gaps=len(missing.intersection(ids)),review_gaps=len(set(ids)-set(full)),
          same_record=sum(rc[i]['archival_scope']=='same_record_full'for i in ids),
          target_registration_missing=len(subsets['no_target'].intersection(ids)),target_pairs=f('minimum_target_pairs'),
          public_pairs=f('minimum_public_pairs'),private_pairs=f('minimum_private_pairs'),all_pairs=f('minimum_pairs')))
    summary=dict(phase='P5.58',cases=len(rows),groups=len(groups),unknown_usage=sum(x['usage']=='unknown'for x in groups.values()),
        source_batches=len(batches),primary_batches=len(set(state(i)for i in PLAN)),current=r['version'],by_track=counts,
        added=0,revised=0,removed=0,net=0,active=r['summary']['frozen_tasks'],authorized=r['summary']['authorized_tasks'],
        gap_to_114=r['summary']['gap_to_114'],gap_to_120=r['summary']['gap_to_120'],conditional_ceiling=len(IDS-missing),
        held_entries=sorted(missing),with_entry_and_review=len(set(full)-missing),models_released=0,
        technical_pairs=r['technical_pairs'],same_record=sum(x['archival_scope']=='same_record_full'for x in rc.values()),
        all_changed_read=sum(x['archival_scope']=='same_record_full'and int(x['read_on_both'])==int(x['exact_files'])for x in rc.values()),
        historical_runtime_targets=sum(int(x['historical_targets'])for x in ob.values()),exact_files=sum(int(x['exact_files'])for x in rc.values()),
        read_both=sum(int(x['read_on_both'])for x in rc.values()),minimum_pairs={k:sum(x[k]for x in batches)
                      for k in ('target_pairs','public_pairs','private_pairs','all_pairs')},P6=False)
    return {'active.csv':table(rows),'status.zh.csv':table(cn),'minimum.csv':table(minimum),'sources.csv':table(batches),
        'double-build.json':encoded(r),'summary.json':encoded(summary)}
if __name__=='__main__':
    a=flags()
    save(58,render(rebuild()if a.private else view(58,'double-build.json')),a.create)
    print(view(58,'summary.json'))
