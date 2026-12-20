"""Reconcile Q1–Q3, allowing coverage increases only from verified historical rows."""
from collections import Counter
from pathlib import Path
import argparse
import sys
B = Path(__file__).resolve().parent
sys.path.insert(0,str(B))
from ledger import EX, V3, start, PHASE
from common import compare, encoded, keyed, load, require, table, IDS


def additions():
    queue, _, _ = start()
    prior = keyed(V3/'scenarios.csv', 'scenario_id')
    conflicts = {}
    scenes = []
    for n in (16,17,18):
        area = PHASE[n]
        d = B/area
        expected = {i for i,x in queue.items() if x['stage']=='P5.'+str(n)}
        delta = keyed(d/'new_scenarios.csv','scenario_id')
        history = keyed(d/'history.csv','scenario_id',set(delta))
        for s,r in delta.items():
            i = r['a_id']
            h = history[s]
            require(i in expected and s.startswith(i+'-') and s not in prior and
                    all(h[k]==v for k,v in r.items()) and h['origin']=='archived_only'
                    and h['decision']=='hold' and h['scoring']=='no' and r['role']=='target'
                    and r['evidence']=='history.csv' and r['configurations'].strip()
                    and r['observations'].strip(), 'unconfirmed attribution '+s)
            scenes.append(dict(a_id=i,scenario_id=s,role=r['role'],origin='p5%d_history'%n,
                            configurations=r['configurations'],observations=r['observations'],
                            scoring='no',evidence='bulk/'+area+'/history.csv',task_id=''))
        for i,x in keyed(d/'conflicts.csv').items():
            require(i in expected and i not in conflicts and x['reason'] and x['next_step'], 'dispute')
            conflicts[i]=x
    keyed(scenes, 'scenario_id')
    return scenes, conflicts


def current():
    q,groups,usage = start()
    records = {}
    for n in (15,16,17,18):
        for i,r in keyed(B/PHASE[n]/'findings.csv').items():
            require(i not in records, 'duplicated assessment')
            records[i]=r
    main = [i for i,r in q.items() if r['pool']=='主攻']
    require(len(records)==len(main)==40 and set(main)==set(records), 'main workload')
    extended, conflicts = additions()
    targets = Counter(r['a_id'] for r in extended)
    checks = keyed(load(B/'intake/checkpoint.json')['rows'],ids=IDS)
    rows = []
    for i in main:
        r = records[i]
        x = q[i]
        require(not checks[i]['technical'] and not checks[i]['ready'] and not checks[i]['signed'], 'cutoff')
        count = int(x['known_target_scenarios'])+targets[i]
        rows.append(dict(a_id=i,track=x['track'],batch=x['batch'],isolation_group=x['isolation_group'],
                     linked_usage_ids=x['also_check_usage'],known_targets=count,added_targets=targets[i],
                     matched_public=x['public_pair'],private_observation=x['private_observation'],
                     primary_gap=conflicts.get(i,{}).get('reason',r['primary_gap']),
                     gates_not_cleared='G1 G2 G3 G4 G5 G6',gate_detail='admission/v1-candidate.3/gates.csv#'+i,
                     update=r['finding'],next_step=conflicts.get(i,r)['next_step'],ready='no',signed='no',decision='hold'))
    triple = [r['a_id'] for r in rows if r['known_targets'] and r['matched_public']=='1'
              and r['private_observation']=='matched']
    summary=dict(assessed=len(rows),groups=len({x['isolation_group'] for x in rows}),usage_ids=sorted(usage),
                 tracks=dict(Counter(x['track'] for x in rows)),with_three_record_types=triple,
                 historical_targets_added=len(extended),held=40,review_queue=0,approvals=0,
                 shortfall=30,additional_pending=30,additional_blocked=50,review_capacity_estimate=None)
    return {B/'main-pool.csv':table(rows),B/'main-pool.json':encoded(summary)}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--create',action='store_true')
    compare(current(),p.parse_args().create)
    print('40 primary reviews / 44 usage records, no reviewer handoff.')
