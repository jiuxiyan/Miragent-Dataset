"""Join all case stages without replacing earlier evidence or confusing observations with approvals."""
from core import *
import argparse
from rolling import check_files
from itertools import chain

END=OUT/'P5.48'
COMPILE=set(members(40))
RUNTIME=IDS-COMPILE
SIX=set(members(47))
FIRST=members(41)+members(42)
BLOCKED={i for i,r in ROSTER.items()if r['v4_status']=='阻塞'}
NO_TARGET={i for i,r in ROSTER.items()if r['prior_cohort'] not in {'target_only','three_kinds'}}
UNREG={i for i,r in ROSTER.items()if r['prior_cohort']=='unregistered'}
FIRST_NOTES={
'A-119':'核无额外特性基线、可选配置、维护出处及文档边界',
'A-075':'核两项编译场景的共同目标、维护改动与资源状态',
'A-082':'核两项预期诊断、维护树与后续版本的区别，分开四份旧回执',
'A-078':'核两项编译诊断、主配置与原锁差别、两类正常对照的覆盖价值',
'A-061':'核两端历史选包记录与原工作树的关系。不得沿用 A-078 的编译结论',
'A-094':'核原锁可编译与主配置受阻的区别。不得沿用 A-078 的编译结论'}

def stage(n,name):return load(OUT/f'P5.{n}'/name)
def snapshot():
    result=stage(48,'double-build.json')
    base=load(V5/'summary.json')
    actual={p.name:p.read_bytes() for p in V5.iterdir() if p.resolve()==p and p.is_file()}
    require(result['version_digest']==sha(actual['digests.json'])==root_check()['digests.json']
        and result['version']==V5.name and result['scope']==SCOPE and result['clean_builds']==2
        and result['compared_files']==len(actual)==12 and result['independent']==load(V5/'independent.json')
        and result['summary']==base and result['catalog']==base['catalog'] and result['authority'] is None
        and result['handoff_count']==result['groups_cleared']==result['completed_groups']==0,
        'archived cut drift')
    packets=keyed(stage(40,'packets.csv'),ids=COMPILE)
    require(result['seals']==fingerprint({i:r['scope_sha256']for i,r in DEC.items()})and
            result['technical']==len(packets)==4 and result['technical_pairs']==sum(int(v['required']) for v in packets.values())
            and all(DEC[i]['scope_sha256']==v['scope_at_cut']for i,v in packets.items()),'technical scope drift')
    rows=[]
    for i,r in DEC.items():
        require(r['usage']=='unknown' and r['signed']==r['ready']=='False' and r['handoff']=='none'
            and r['decision']=='hold' and not any(r[k]for k in ('decision_sha256','handoff_sha256','task_id','objective_sha256'))
            and (r['technical']=='True')==(i in COMPILE),'not the archived snapshot')
        rows.append({k:(v=='True' if k in {'technical','signed','ready'} else v) for k,v in r.items()})
    check_files(actual,dict(rows=rows,scores=[],scope=SCOPE,catalog_sha256=result['catalog'],
          authority_sha256=None,platform_sha256=load(MAC/'baseline.json')['environment'],
          independent=result['independent']),V5.name,False,{})
    return result

def bounds(missing,nonindependent,active):
    require(set(missing)|set(nonindependent)|set(active)<=IDS,'unknown task in bounds')
    lost=set(missing)|set(nonindependent)
    require(not lost.intersection(active) and len(set(active))==len(active),'invalid active representative set')
    maximum=len(IDS)-len(lost)
    return dict(missing=len(set(missing)),nonindependent=len(set(nonindependent)),
        unique_losses=len(lost),ceiling=maximum,margin_to_114=maximum-114,active=len(active),
        gap_to_114=max(0,114-len(active)),gap_to_120=max(0,120-len(active)))

def index():
    changes=keyed(list(chain.from_iterable(stage(p,'changes.csv')for p in (41,42,43))),ids=RUNTIME)
    direct=keyed(stage(43,'direct-links.csv'))
    views=keyed(stage(43,'effective-views.csv'))
    review=keyed(stage(43,'review.csv'))
    coverage=keyed(stage(44,'coverage.csv'),ids=IDS)
    ref=keyed(stage(44,'projects.csv'),ids=members(44))
    updated=keyed(stage(44,'output-cases.csv'))
    disputes=keyed(stage(45,'review.csv'),ids=members(45))
    normal=stage(46,'distinctions.json')
    normal_by_id=normal['cases']
    extra={r['a_id']:r['remaining'] for r in stage(46,'coverage.csv')}
    build=keyed(stage(46,'build-scope.csv'))
    missing=keyed(stage(47,'missing.csv'),ids=SIX)
    earlier=keyed(stage(47,'history.csv'),ids=IDS)
    arch=keyed(stage(41,'runtime.csv'),ids=RUNTIME)
    prep=keyed(stage(41,'priority.csv')+stage(42,'priority.csv'),ids=FIRST)
    check=keyed(stage(43,'results.csv'),ids=members(43))
    groups=keyed(stage(39,'groups.csv'),'group',ids=GROUPS.keys())
    require(set(extra)==set(normal_by_id) and set(build)|set(extra)==set(members(46)) and
            len(views)==95 and sum(int(v['review_files']) for v in views.values())==1527 and
            IDS-set(views)=={i for i,r in review.items()if int(r['unresolved'])}and
            {i for i,r in OLD.items() if r['original_entry']=='missing'}==SIX,'case coverage')
    rows=[]
    for i,r in ROSTER.items():
        group=r['isolation_group']
        compile_case=i in COMPILE
        decision=DEC[i]
        stable=OLD[i]
        v=views.get(i)
        extra_view=review.get(i,{})
        direct_match=int(direct.get(i,{}).get('read_on_both',0))
        main_match=int(changes.get(i,{}).get('both_read_files',0))
        source_match=('both' if direct_match and main_match else 'main' if main_match else 'original_lock'
                      if direct_match else 'none')
        require(groups[group]['usage']==earlier[i]['usage']==decision['usage']=='unknown'and
            earlier[i]['source_batch']==r['source_batch']and coverage[i]['phase']==r['phase'],'wrong group or delivery')
        if not compile_case:
            require(arch[i]['pinned_target_pair']=='missing' and arch[i]['source_batch']==r['source_batch'] and
                 (int(arch[i]['original_entries'])==0)==(i in missing)and
                 changes[i]['isolated_change']==stable['isolated_change']=='incomplete','incorrect runtime gap')
        g4='review_pending'
        owner=r['first_role']
        if compile_case:
            g4='prechecked'
            action=FIRST_NOTES[i]+'。先核全组用途、授权和回避，再按新范围交接并独立逐题决定'
        elif i in prep:action=prep[i]['G3']+'。'+prep[i]['G5']
        elif i in check:action=check[i]['next_check']
        elif i in ref:action=ref[i]['next_check']
        elif i in disputes:
            g4='prior_dispute'
            action=disputes[i]['needed']
        elif i in normal_by_id:
            g4=normal_by_id[i]
            action=extra[i]
            if i in normal['review_set']:owner='独立行为复核与评测维护'
        elif i in build:
            g4='library_compile_blocked'
            action=build[i]['explanation']
        elif i in missing:
            g4='missing_original'
            action='补回 '+r['source_batch']+' 的非空入口、工程版本及原始描述绑定，按原编号复核'
        else:raise ValueError('unclassified task')
        rows.append(dict(a_id=i,track=r['track'],phase=r['phase'],batch=r['batch'],group=group,
            group_members=groups[group]['members'],source_batch=r['source_batch'],other_batches=earlier[i]['other_batches'],
            original_status=r['v4_status'],prior_cohort=r['prior_cohort'],baseline_gap=r['v5_primary_gap'],
            G1_entry=stable['original_entry'],G2_review_copy=v['current']if v else 'incomplete',
            withheld_files=int(v['review_files'])if v else 0,remaining_visibility=extra_view.get('issues',''),
            model_release='withheld',G3_target=stable['mac_required_target'],G4_review=g4,
            G5_change=stable['isolated_change'],read_evidence='packet'if compile_case else source_match,
            G6_usage=decision['usage'],technical=decision['technical'],ready=decision['ready'],handoff=decision['handoff'],
            signed=decision['signed'],decision=decision['decision'],representative=decision['task_id'],active_frozen=False,
            reference_candidates=ref.get(i,{}).get('distinct_total',''),additional_normal=updated.get(i,{}).get('rechecked',''),
            independent_clarification=i in normal['review_set'],next_role=owner,priority_check=action,
            evidence='P5.'+r['phase'].split('.')[1]+'/README.md',scope_at_cut=decision['scope_sha256']))
    return rows

def validate_index(rows):
    keyed(rows,ids=IDS)
    require([r['a_id']for r in rows]==list(ROSTER),'queue changed')
    for r in rows:
        i=r['a_id']
        require(all(str(r[k])==str(DEC[i][k])for k in ('track','signed','decision','technical','ready','handoff'))and
            r['group']==DEC[i]['isolation_group']and r['scope_at_cut']==DEC[i]['scope_sha256']and
            r['G6_usage']==DEC[i]['usage'] and r['representative']==DEC[i]['task_id'] and
            r['model_release']=='withheld' and not r['active_frozen'],'unjustified status change')
        require((r['G1_entry']=='missing')==(i in SIX) and (r['G2_review_copy']=='incomplete')==
             bool(r['remaining_visibility'])==(r['withheld_files']==0) and (r['G3_target']=='incomplete')==
             (r['G5_change']=='incomplete')==(i in RUNTIME)and
             (r['G4_review']in ('prior_dispute','assertion_differs','output_differs'))==r['independent_clarification']
             and (r['G4_review']=='prechecked')==(i in COMPILE) and r['priority_check'] and r['next_role'],
             'unsupported observation or gate label')
    missing={r['a_id']for r in rows if r['G1_entry']=='missing'}
    flagged={r['a_id']for r in rows if r['independent_clarification']}
    require(missing==SIX and flagged==set(stage(46,'distinctions.json')['review_set'])and
      {r['a_id']for r in rows if r['G2_review_copy']!='incomplete'}==set(keyed(stage(43,'effective-views.csv')))
      and sum(r['withheld_files']for r in rows)==1527,'inconsistent follow-up populations')

def counts(rows):
    return dict(cases=len(rows),runtime=sum(r['track']=='runtime'for r in rows),
        blocked=sum(r['a_id']in BLOCKED for r in rows),unregistered=sum(r['a_id']in UNREG for r in rows),
        missing_entry=sum(r['G1_entry']=='missing'for r in rows),
        review_copy=sum(r['G2_review_copy']!='incomplete'for r in rows),
        new_copy=sum(r['G2_review_copy']=='additional'for r in rows),
        runtime_read_lead=sum(r['read_evidence']in {'main','original_lock','both'}for r in rows),
        flagged_for_review=sum(r['independent_clarification']for r in rows),
        technical=sum(r['technical']=='True' for r in rows),
        awaiting_group_use=sum(r['technical']=='True'and r['G6_usage']=='unknown' for r in rows),
        ready_not_sent=sum(r['ready']=='True'and r['handoff']=='none' for r in rows),
        submitted_pending=sum(r['handoff']=='submitted' and r['signed']=='False'for r in rows),
        returned=sum(r['handoff']=='returned'for r in rows),signed=sum(r['signed']=='True'for r in rows),
        approved_unfrozen=sum(r['decision']=='admit'and not r['active_frozen']for r in rows),
        frozen=sum(r['active_frozen']for r in rows))

def priorities(rows):
    by=keyed(rows)
    packet=keyed(stage(40,'packets.csv'))
    source=keyed(stage(39,'groups.csv'),'group')
    members_first=stage(40,'members.csv')
    checklist=[]
    for x in members_first:
        i,g=x['a_id'],x['group']
        r=by[i]
        p=packet.get(i,{})
        require(r['group']==g and i in FIRST_NOTES and r['technical']==x['technical']and
                (not p or p['scope_at_cut']==r['scope_at_cut']),'first group mismatch')
        checklist.append(dict(group=g,a_id=i,track=r['track'],members=r['group_members'],technical=r['technical'],
            required_pairs=p.get('required',''),scope_at_cut=r['scope_at_cut'],usage_check=source[g]['next_evidence'],
            technical_check=FIRST_NOTES[i],group_check='三题分别签认，可据实暂缓未齐项' if g=='A-061' else '单题独立决定',
            current_handoff=r['handoff'],signed=r['signed'],external_delivery='none'))
    require(set(keyed(checklist))==set(FIRST_NOTES),'missing joint member')
    triage=[]
    for i in FIRST:
        r=by[i]
        if r['read_evidence']=='none':continue
        triage.append(dict(a_id=i,batch=r['batch'],group=r['group'],group_members=r['group_members'],
            source_batch=r['source_batch'],prior_cohort=r['prior_cohort'],review_copy=r['G2_review_copy'],
            G3='授权评测方提供同一配置逐项双端原始回执和环境依据',
            G4='独立评测方核允许结果、角色边界和私有回归增益',
            G5='维护方核单题改动、实际读取和校准回执',specific=r['priority_check'],
            G6='方法负责人核组内实际用途，独立评测方核授权、回避和逐题决定',formal_credit=0))
    return checklist,triage

def summary_tables(rows):
    subsets={'all':IDS,'compile':COMPILE,'runtime':RUNTIME,'prior_blocked':BLOCKED,
            'no_historical_target':NO_TARGET,'unregistered':UNREG,'priority_26':set(FIRST),
            'pilot_41A':{i for i,r in ROSTER.items()if r['batch']=='41A'},
            'pilot_41B':{i for i,r in ROSTER.items()if r['batch']=='41B'}}
    require([len(s) for s in subsets.values()]==[120,4,116,50,80,75,26,5,3],'old cohorts')
    cohorts=[]
    for name,s in subsets.items():
        cohorts.append(dict(cohort=name,**counts([r for r in rows if r['a_id']in s]),
             minimum_for_114=max(0,len(s)-(len(IDS)-114)),minimum_if_six_missing=max(0,114-len(IDS-(s|SIX))),
             maximum_while_six_missing=len(s-SIX)))
    batches=[]
    for level in ['phase','batch']:
        for name in sorted({r[level]for r in rows}):
            part=[r for r in rows if r[level]==name]
            batches.append(dict(level=level,name=name,ids=' '.join(r['a_id']for r in part),**counts(part)))
        require(sum(r['cases']for r in batches if r['level']==level)==120,'not a complete partition')
    require(len(batches)==39,'unexpected schedule')
    return cohorts,batches

def render():
    audited=snapshot()
    rows=index()
    validate_index(rows)
    cohorts,batches=summary_tables(rows)
    first,priority=priorities(rows)
    all_counts=counts(rows)
    limits=bounds(SIX,set(),[])
    require(limits['ceiling']==stage(47,'summary.json')['conditional_max']==114 and
            len(priority)==9 and all_counts['runtime_read_lead']==28 and all_counts['flagged_for_review']==17
            and all_counts['technical']==audited['technical']and all_counts['frozen']==audited['summary']['frozen_tasks']
            and all_counts['review_copy']==95 and all_counts['new_copy']==19 and all_counts['awaiting_group_use']==4,
            'unreconciled aggregate')
    checked_sources={p.relative_to(OUT).as_posix():sha(p.read_bytes())for p in sorted(OUT.glob('P5.*/**/*'))
            if p.is_file() and p.suffix in {'.csv','.json'} and (p.parent!=END or p.name=='double-build.json')}
    summary=dict(scope=SCOPE,version=V5.name,state='candidate_only',release_change=False,
        existing_version_verified=True,release_hash=audited['version_digest'],phase_count=10,
        main_phases=8,main_batches=31,groups=len(GROUPS),usage_unknown_groups=stage(39,'summary.json')['unknown'],
        active_movement=dict(added=0,revised=0,removed=0,net=0,active=0),targets=limits,totals=all_counts,
        by_track={r['cohort']:counts([v for v in rows if v['track']==r['cohort']])
                  for r in cohorts if r['cohort']in {'compile','runtime'}},
        official_denominator=None,model_release=0,method_runs=0,repair_rate=None,
        technical_pairs=audited['technical_pairs'],approved_pairs=audited['independent']['required_pairs'],
        high_priority_runtime=[r['a_id']for r in priority],stage44=stage(44,'summary.json'),
        additional_normal_observations=stage(44,'linked-summary.json')['normal_observations']+stage(46,'summary.json')['observations'],
        held_for_clarification=stage(46,'distinctions.json')['review_set'],source_count=len(checked_sources),
        active_target_met=False,phase6_started=False)
    files={'source-digests.json':encoded(checked_sources),'summary.json':encoded(summary),'final.csv':table(rows),
           'cohorts.csv':table(cohorts),'batches.csv':table(batches),
           'first-groups.csv':table(first),'runtime-priority.csv':table(priority)}
    return files

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    output(48,render(),a.create)
    print(stage(48,'summary.json')['totals'])
