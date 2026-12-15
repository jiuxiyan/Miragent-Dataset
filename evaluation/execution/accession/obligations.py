"""Minimum documentary coverage implied by the archived catalog. Add no scenarios or receipt claims."""
from register import *
from intake import gate
from release_compare import PHASES
CATALOG=load(V4/'scenarios.csv')
PILOT=load(EX/'admission/review/configurations.csv')
HISTORY=keyed(OUT/'P5.41/runtime.csv',ids=IDS-set(cohort(50)))

def obligations(i):
    prior=[r for r in CATALOG if r['a_id']==i]
    targets={x['scenario_id']for x in prior if x['role']=='target'}
    pins=[x for x in PILOT if x['a_id']==i]
    profiles={x['configuration']for x in pins}
    fixed=[(x['scenario_id'],x['configuration'])for x in pins if x['role']=='target']
    require(all(sid in targets for sid,cfg in fixed) and len(fixed)==len(set(fixed)),'invalid pilot mapping')
    configs=max(1,len(profiles))
    count=max(configs,len(fixed)+len(targets-{s for s,cfg in fixed}))
    controls={tag:max(configs,sum(row['role']==tag for row in pins)) for tag in ('legal_control','private_regression')}
    require((not targets)==(BASE[i]['prior_cohort']not in {'target_only','three_kinds'}),'historical target changed')
    require(HISTORY[i]['pinned_target_pair']=='missing'and HISTORY[i]['source_batch']==batch(i),'reopen target receipts')
    return dict(a_id=i,batch=state(i),source=batch(i),group=BASE[i]['group'],historical_targets=len(targets),
       fixed_target_pairs=len(fixed),minimum_configurations=configs,minimum_target_pairs=count,
       minimum_public_pairs=controls['legal_control'],minimum_private_pairs=controls['private_regression'],
       minimum_pairs=count+sum(controls.values()),missing_target_registration=not targets,
       scenario_catalog=fingerprint(sorted(prior,key=lambda r:r['scenario_id'])),prior_pins=fingerprint(pins))
def assess(phase):
    data=keyed(view(phase,'release-check.csv'),ids=cohort(phase))
    scope=keyed(PRIOR/'visibility-hold.csv')
    checked=[]
    for i in cohort(phase):
        t=BASE[i];metadata=data[i]
        scope_ok=t['G2_review_copy']!='incomplete'
        require(t['G3_target']==t['G5_change']=='incomplete'and t['technical']=='False' and t['G6_usage']=='unknown'
          and scope_ok==(i not in scope),'evidence changed')
        o=obligations(i)
        checked.append(dict(**o,G1=t['G1_entry'],G2=t['G2_review_copy'],G3='no_current_receipts',
                     G4=t['G4_review'],G5='not_calibrated',G6='unknown',release_match=metadata['archival_scope'],
                     read_pairs=int(metadata['read_on_both']),dispute=t['independent_clarification'],
                     scope_at_cut=t['scope_at_cut'],technical=False,actual_handoff='none',signed=False,formal_credit=0))
    values=load(OUT/'P5.41/sources.csv')
    total=lambda k:sum(r[k]for r in checked)
    info=dict(**blocked(phase,cohort(phase)),source_batches=len({r['source']for r in checked}),
          cases_with_target=sum(r['historical_targets']>0 for r in checked),
          history_target_count=total('historical_targets'),no_target=total('missing_target_registration'),
          minimum_target_pairs=total('minimum_target_pairs'),minimum_paired_checks=total('minimum_pairs'),
          technical=0,new_target_receipts=0,missing_calibration=len(checked),
          full_src_changes=sum(r['release_match']=='same_record_full'for r in checked))
    return {'obligations.csv':table(checked),'obligations.json':encoded(info)}

def controlled(phase):
    report=baseline_report()
    require(gate.production()[2]==PILOT,'pilot matrix changed')
    by=keyed(report['rows'],ids=IDS)
    for i in cohort(phase):
        t=by[i]
        require(not t['technical']and not t['signed'] and t['handoff']=='none'and t['usage']=='unknown'and
            'missing_technical_packet'in t['findings']and not t['required'],'updated evidence found')
        for name in ('scenarios.bulk.json','packet.bulk.json','usage.bulk.json','decision.bulk.json','handoff.mac.json'):
            f=RECORDS/i/name
            require(not f.exists() and not f.is_symlink(),'later material requires live review')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase',type=int,choices=PHASES,required=True)
    p.add_argument('--create',action='store_true')
    p.add_argument('--private',action='store_true')
    a=p.parse_args()
    require(not a.create or a.private,'current absence must be checked')
    if a.private:controlled(a.phase)
    save(a.phase,assess(a.phase),a.create)
    print(view(a.phase,'obligations.json'))
