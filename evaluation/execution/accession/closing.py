"""Consolidate evidence, keeping upper bounds and incomplete cases apart from current representative counts."""
from register import *
import worklists as wl
import transitions as tr
from status import coverage
from rolling import validate_destination

def snapshot():
    current=tr.recheck()
    require(tr.historic(*current)=={name:(out(63)/name).read_bytes()for name in ['snapshot.csv','summary.json']},
         'changed credential inventory')
    data,files=live(V5.name)
    validate_destination(V5,files)
    return data

def level(inputs,issues):
    x=inputs
    if x['technical']=='True':return '等待用途与授权'
    if x['G1']=='missing':return '先补原件'
    if x['a_id']in wl.BEHAVIOR:return '先核行为裁定'
    if issues:return '先核文件边界'
    if not int(x['registered_targets']):return '先核目标登记'
    return '核同配置回执与单题校准'

def render(current):
    require(current==view(58,'double-build.json')and current['summary']==load(V5/'summary.json')
        and current['version_digest']==view(63,'summary.json')['release_digest']and not current['summary']['authorized_tasks']
        and not current['summary']['frozen_tasks'],'reopen authorized changes')
    IDs=set(PLAN)
    old=keyed(view(58,'status.zh.csv'),'原编号',ids=IDs)
    recent=keyed(view(63,'snapshot.csv'),ids=IDs)
    lost=set(cohort(57))
    derived=[];human=[]
    for i in PLAN:
        b=wl.CURRENT[i];j=recent[i];d=wl.details(i);meta=wl.TRACE[i]
        full=wl.ART.get(i)
        parts=[v for v in wl.HOLD if v['a_id']==i]
        issue='。'.join(dict.fromkeys(v['action']for v in parts))
        require(bool(parts)!=bool(full)and b['scope_at_cut']==DEC[i]['scope_sha256'] and
          all(j[k]==b[k]for k in ('group','track','ready','technical','signed','handoff'))and
          j['counts_as_approved']=='False'and b['frozen']=='False'and b['G6']==j['usage']=='unknown',
          'scope or state drift')
        label=level(b,parts)
        view_step=full['provenance']if full else 'incomplete'
        row={**b,'review_copy':view_step,'files':d['files'],'unresolved':len(parts),
             'method_link_files':int(meta['distinct_files']),'source_and_review':bool(full and i not in lost),
             'needs_behavior_review':i in wl.BEHAVIOR,'narrowed_inputs':i in wl.FOCUS,
             'group_usage_pending':True,'signed_disposition':j['signed'],'active_formal_credit':0}
        derived.append(row)
        original=old[i]
        info={k:original[k]for k in ('原编号','库名','旧版','参考端版本','轨道','隔离组','同组其他编号',
              '采集批次','主阶段','批次','技术预检','可送审','实际交接','独立决定','正式冻结')}
        actions=['研究与方法负责人','评测组织']
        if i not in wl.COMPILE:
            if i in lost or not int(b['registered_targets']):actions.append('采集归档方')
            actions.extend(['授权评测方','工程维护方'])
        if i in wl.BEHAVIOR:actions.append('独立行为复核人')
        if parts:actions.append('可见范围复核人')
        info.update({'当前优先项':label,'下一项事实':d['next'],'逐题核查重点':d['issue'],'需补材料的角色':'、'.join(actions),
           '用途关联核对':d['history'],'历史用途声明':d['earlier'],'G1 原始入口':d['origin'],
           'G2 受控副本':(view_step+'，未放行')if full else '不完整，未放行',
           '受控副本文件数':d['files'],'待核文件数':len(parts),'文件边界待办':issue,
           '同时具备入口和副本':'是'if row['source_and_review']else '否'})
        info.update({k:original[k]for k in ('G3 同配置目标','G4 正常行为与回归','G5 单题维护校准','G6 整组用途',
            '维护与编译读取关系','历史登记','原第四版状态','源码差异对应','完整对应文件数','对应文件两端均有读取记录',
            '目标配对最低需求','两类对照配对最低需求','另见早期批次','证据索引')})
        info.update({'技术说明':d['technical'],'全组办理范围':d['members'],'用途核查顺序':PLAN[i]['用途核查顺序'],
                     '全组证据索引':'accession/P5.62/groups.csv','关联线索索引':'accession/P5.61/members.csv'})
        require(all((EX/v).is_file()for k,v in info.items()if k.endswith('索引')),'absent evidence')
        human.append(info)
    active=keyed(derived,ids=IDs)
    runtime=IDs-set(wl.COMPILE)
    target={i for i in runtime if int(active[i]['registered_targets'])}
    selected=IDs-lost
    eligible=runtime-lost
    total=lambda ids,key:sum(int(active[i][key])for i in ids)
    require(set(i for i in IDs if active[i]['G1']=='missing')==lost and not lost&target,'original register drift')
    cohorts=dict(compile=set(wl.COMPILE),runtime=runtime,original_blocked={i for i,r in active.items()if r['original_status']=='阻塞'},
            no_target=runtime-target,unregistered={i for i,r in active.items()if r['history']=='unregistered'},
            unresolved_visibility=IDs-set(wl.ART),behavior=set(wl.BEHAVIOR),
            historic_links={i for i,r in active.items()if int(r['method_link_files'])},
            overlap_heldout_logs={i for i,t in wl.TRACE.items()if int(t['log_alias_objects'])and int(t['heldout_alias_rows'])})
    milestones=[]
    for k in (1,10,30,60,90,114,120):
        n=current['summary']['frozen_tasks']
        milestones.append(dict(target=k,current=n,to_go=max(0,k-n),min_runtime=max(0,k-len(wl.COMPILE)),
             min_original_blocked=max(0,k-len(IDs-cohorts['original_blocked'])),min_without_target=max(0,k-len(IDs-cohorts['no_target'])),
             min_unregistered=max(0,k-len(IDs-cohorts['unregistered'])),minimum_origin_recoveries=max(0,k-len(selected))))
    sources=[]
    for k,t in wl.WAVES.items():
        ids=t['members'].split()
        sources.append(dict(t,review_gaps=len(set(ids)-set(wl.ART)),
            usage_lead_members=' '.join(i for i in ids if i in cohorts['historic_links']),
            disputed=' '.join(i for i in ids if i in wl.BEHAVIOR),frozen=0))
    track_counts={}
    for k,stat in current['summary']['track_counts'].items():
        ids={i for i,t in active.items() if t['track']==k}
        track_counts[k]=dict(stat,has_entry=len(ids-lost),has_view=len(ids&wl.ART.keys()),
                both=len(ids&wl.ART.keys()-lost),views_files=total(ids,'files'),view_issues=total(ids,'unresolved'),
                usage_leads=len(ids&cohorts['historic_links']),handoffs=sum(active[i]['handoff']=='submitted'for i in ids))
    s=view(58,'summary.json')
    targets=total(eligible,'minimum_target_pairs')
    controls=total(eligible,'minimum_control_pairs')
    summary=dict(scope=SCOPE,stage='P5.64',version=V5.name,cases=len(IDs),groups=len(GROUPS),sources=len(sources),
        batches=len(set(state(i)for i in PLAN)),unsigned_groups=len(GROUPS)-current['groups_cleared'],
        case_counts={k:len(v)for k,v in cohorts.items()},by_track=track_counts,with_review=len(wl.ART),
        with_entry_and_review=len(set(wl.ART)-lost),review_files=total(IDs,'files'),view_issues=total(IDs,'unresolved'),
        review_increase=len(wl.ART)-len(load(OUT/'P5.43/effective-views.csv')),first_technical_runtime=0,
        missing=sorted(lost),conditional_maximum=len(selected),required_remaining_groups=len({BASE[i]['group']for i in selected}),
        if_all_with_entry=dict(runtime=len(eligible),target_pairs=targets,control_pairs=controls,combined=targets+controls),
        if_all_originals=s['minimum_pairs'],approved=current['summary']['authorized_tasks'],frozen=current['summary']['frozen_tasks'],
        change=dict(added=0,revised=0,removed=0,net=0),gap_to_114=current['summary']['gap_to_114'],
        gap_to_120=current['summary']['gap_to_120'],model_release=0,formal_denominator=None,method_experiments=0,
        double_build_files=current['compared_files'],verified_from_blank=current['clean_builds'],P6_started=False)
    require(summary['with_review']==109 and summary['with_entry_and_review']==103 and summary['review_files']==2517 and
          summary['view_issues']==15 and targets+controls==363 and summary['required_remaining_groups']==105
          and summary['review_increase']==14 and sum(int(v['cases'])for v in sources)==len(runtime)and
          sum(int(v['review_gaps'])for v in sources)==len(cohorts['unresolved_visibility']),'unreconciled ledger')
    return {'final.csv':table(derived),'status.zh.csv':wl.clean_table(human),'sources.csv':table(sources),
       'minimum.csv':table(coverage(IDs,cohorts,lost)),'milestones.csv':table(milestones),
       'summary.json':encoded(summary),'double-build.json':encoded(current)}
if __name__=='__main__':
    a=flags()
    save(64,render(snapshot()if a.private else view(64,'double-build.json')),a.create)
    print(view(64,'summary.json')['if_all_with_entry'])
