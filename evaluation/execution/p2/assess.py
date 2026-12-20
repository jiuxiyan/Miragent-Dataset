"""Join P1–P2 observations as evidence for review, not as approvals."""
import csv
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
def load(name):
    return json.loads((HERE/name).read_bytes())


def summarize():
    hist=load('history/history.json')
    pairs=load('../p1/public.json')
    checks=load('regression/summary.json')
    bindings=load('binding.json')
    screening={x['a_id']:x for x in csv.DictReader((HERE/'input-audit.csv').open(encoding='utf8'))}
    if hist['new_target_runs'] or hist['approvals_granted'] or checks['approval']!='pending':
        raise ValueError('unexpected admission state')
    records=[]
    for case in hist['cases']:
        cid=case['a_id']
        by_side={r['side']:r for r in pairs if r['a_id']==cid}
        independent=[r for r in checks['rows'] if r['a_id']==cid]
        marker=[r for r in bindings['observations'] if r['a_id']==cid]
        if sorted(by_side)!=['old','reference'] or len(independent)!=2 or len(marker)!=3:
            raise ValueError('incomplete pilot results')
        for r in independent:
            other=by_side[r['side']]
            if r['archive_sha256']!=other['archive_sha256'] or not r['matched'] or not other['matched']:
                raise ValueError('legal input mismatch')
        if {r['result'] for r in marker}!={'unchanged','expected','deviation'} or any(
               r['inputs']['source_sha256']!=by_side['old']['archive_sha256'] for r in marker):
            raise ValueError('wrong calibration')
        outcomes=case['paired_scenarios']
        target=[r for r in outcomes if r['role']=='target']
        refclass={'A-062':'normal','A-074':'compile_rejection'}[cid]
        if len(target)!=4 or not all(r['old']=='runtime_ub' and r['reference']==refclass and
                                     r['records_per_arm']==2 for r in target):
            raise ValueError('historical target matrix')
        if screening[cid]['release']!='held_for_review':
            raise ValueError('unreviewed release')
        records.append(dict(a_id=cid,historical_reference=refclass,history_cells=case['primary_cells'],
            historical_receipt_pairs=case['log_status_pairs'],public_observations=2,private_observations=2,
            binding_fixtures=len(marker),source_review=screening[cid]['flags'].split('|'),
            target_pair_replay='not_run',semantic_review='pending',decision='hold',
            reason=['historical_environment_only','candidate_binding_calibration_only',
                    'input_review_pending','human_review_pending',
                    'profile_specific_probe' if cid=='A-062' else 'supplemental_outcomes_not_uniform']))
    if {r['a_id'] for r in records}!={'A-062','A-074'} or len(records)!=2:
        raise ValueError('pilot membership')
    return records


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    dest=HERE/'decisions.json'
    b=(json.dumps(summarize(),indent=2)+'\n').encode()
    if args.create:
        with dest.open('xb') as f:f.write(b)
    if dest.read_bytes()!=b:
        raise ValueError('decision drift')
    print('Two pilot reviews reconciled. Both held pending additional evidence.')
