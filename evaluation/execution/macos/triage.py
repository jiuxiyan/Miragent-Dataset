"""Revisit every still-unfrozen original ID after the last scheduled batch, retaining conflicts."""
import argparse
from collections import Counter,defaultdict

from catalog import EX,HERE,V4,compare,encoded,fingerprint,keyed,load,queue,require,table
from intake import scan

B=HERE/'batches'
OUT=B/'P5.36'
NARROW={'A-003','A-037','A-043','A-051','A-053','A-054','A-058','A-069','A-080','A-081','A-089','A-116'}
PENDING={'A-001','A-016','A-023','A-036','A-037','A-043','A-046','A-050','A-058','A-063','A-071',
         'A-083','A-097','A-108','A-115'}


def classify(r):
    if int(r['v4_registered_targets']):
        return 'three_kinds' if r['v4_matched_private']=='1' else 'target_only'
    if r['v4_matched_private']=='1':return 'two_controls'
    return 'public_only' if r['v4_matched_public']=='1' else 'unregistered'


def original():
    rows=defaultdict(list)
    for p in sorted(B.glob('P5.*/original.csv'))+[OUT/'late.csv',OUT/'alternative-records.csv']:
        for r in load(p):
            require(r['compile']==r['miri']=='pass','supplementary observation needs adjudication')
            rows[r['a_id']].append(r)
    return rows


def review():
    current=scan()
    require(not current['scores'] and not current['authority_sha256'],'authority has changed')
    status=keyed(current['rows'])
    visible=keyed(HERE/'provenance/review.csv')
    entries=keyed(HERE/'provenance/entries.csv')
    old=keyed(HERE/'provenance/pairs.csv')
    missing=set(load(HERE/'recovery.json')['cases'])
    main=keyed([x for f in sorted(B.glob('P5.*/cases.csv')) for x in load(f)])
    additional=original()
    compiler=defaultdict(dict)
    for r in load(HERE/'provenance/compiler.csv'):compiler[r['a_id']][r['side']]=r['status']
    technical={i for i,x in status.items() if x['technical']}
    require(technical=={'A-119','A-075','A-078','A-082'} and len(main)==111,'technical set changed')
    outputs=[]
    for i,q in queue().items():
        live=status[i]
        require(not live['ready'] and not live['signed'] and live['handoff']=='none' and live['usage']=='unknown'
                and live['decision']=='hold','new decision, update checkpoint')
        old_pair=old[i]
        outcome=main.get(i)
        if i in missing:
            require(not outcome and not int(entries[i]['views']),'new original materials')
            public=private='no_original_entry'
            issue='原始入口与来源'
            owner='采集与归档负责人'
            action=q['first_review']+'。按原批次、版本及非空原件重新核验。'
        else:
            if outcome:
                public=outcome['public']
                private=outcome['private']
            else:
                require(i in ['A-119','A-075','A-062'],'missing observation record')
                public=private='pilot_matched'
            if live['technical']:
                issue='待组用途与独立签认'
                owner='研究与方法负责人、评测组织'
                action='核实全组用途、授权与回避，再按封存范围交接并逐题复核。'
            elif i in PENDING:
                issue='正常观察待裁定'
                owner='独立行为复核与评测维护'
                action=outcome['next_step']
            elif i in NARROW:
                issue='正常契约覆盖有限'
                owner='行为契约与评测维护'
                action=outcome['next_step']
            elif public=='compile_blocked' and i not in additional and not outcome['compat'].endswith('private=matched'):
                issue='当前编译受阻'
                owner='工程与依赖维护'
                action=outcome['next_step']
            elif not int(old_pair['matching_lock_reference']):
                issue='参考工程或历史绑定'
                owner='工程与来源核验'
                action=outcome['next_step'] if outcome else q['first_review']
            else:
                issue='运行期同配置目标与单题校准'
                owner='评测维护与独立复核'
                action=outcome['next_step'] if outcome else '两个主场景和配置探针分开审核，补当前目标证据及维护校准。'
        results=additional.get(i,[])
        inputs=compiler[i]
        require(set(inputs)=={'old','reference'},'compiler coverage')
        links={(x['side'],x['source_manifest'],x['lock']) for x in results}
        recovered={x['view'] for x in results if x.get('origin')=='candidate_reference'}
        if any(x['run'].startswith('comparison36') for x in results):
            recovered.update(v['view'] for v in load(OUT/'alternatives.csv') if v['a_id']==i and
                v['registered']=='False' and v['side']=='reference')
        source='macos/pilot/README.md' if not outcome else 'macos/batches/'+q['phase']+'/cases.csv#'+i
        if i=='A-082':source='macos/batches/P5.36/contracts.csv#A-082'
        outputs.append(dict(a_id=i,batch=q['batch'],phase=q['phase'],track=q['track'],group=q['isolation_group'],
             linked_ids=q['also_check_usage'],usage_wave=q['usage_wave'],v4=q['v4_status'],prior_cohort=classify(q),
             source_batch=q['source_batch'],family=q['family'],original_entry='missing' if i in missing else 'present',
             views=entries[i]['views'],common_entries=entries[i]['common_entries'],
             declared_old_locks=old_pair['matching_lock_old'],declared_reference_locks=old_pair['matching_lock_reference'],
             compiler_old=inputs['old'],compiler_reference=inputs['reference'],new_primary_public=public,
             new_primary_private=private,adapted=outcome['adapted'] if outcome else 'False',narrow=i in NARROW,
             disagreement_or_diagnostic=i in PENDING,additional_locked_projects=len(links),
             additional_locked_observations=len(results),candidate_reference_projects=len(recovered),
             visibility=visible[i]['method'],remaining_visibility=visible[i]['blocked_by'],model_release='withheld',
             mac_required_target='verified_static' if i in technical else 'incomplete',
             isolated_change='verified_programmatically' if i in technical else 'incomplete',
             technical=live['technical'],usage=live['usage'],handoff=live['handoff'],signed=live['signed'],
             decision=live['decision'],frozen=False,primary_issue=issue,owner=owner,next_action=action,
             evidence=source,scope_sha256=live['scope_sha256']))
    return outputs


def report(rows,create=False):
    q=queue()
    require(set(keyed(rows))==set(q),'missing ID')
    for r in rows:
        orig=q[r['a_id']]
        require(r['prior_cohort']==classify(orig) and r['group']==orig['isolation_group'] and
                r['track']==orig['track'] and r['owner'] and r['next_action'] and
                str(r['frozen'])=='False' and r['decision']=='hold','different identity')
    stats=dict(original=len(rows),cohorts=Counter(x['prior_cohort'] for x in rows),
               technical=[r['a_id'] for r in rows if str(r['technical'])=='True'],
               incomplete=sum(str(r['technical'])=='False' for r in rows),
               missing=[r['a_id'] for r in rows if r['original_entry']=='missing'],
               with_held_copy=sum(r['visibility']!='hold' for r in rows),
               unresolved_use_groups=len({r['group'] for r in rows if r['usage']=='unknown'}),
               primary_issues=Counter(x['primary_issue'] for x in rows),
               rechecked_projects=sum(int(x['additional_locked_projects']) for x in rows),
               rechecked_observations=sum(int(x['additional_locked_observations']) for x in rows),
               frozen=0)
    compare({OUT/'revisit.csv':table(rows),OUT/'revisit.json':encoded(stats)},create)
    print(stats)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    opt=ap.parse_args()
    require(opt.private or not opt.create,'controlled recheck needed')
    report(review() if opt.private else load(OUT/'revisit.csv'),opt.create)
