"""Audit the bounded pilot evidence without running any historical program."""
import argparse
from collections import Counter
import json
from pathlib import Path

from catalog import (EX,HERE,PRIVATE,STORE,V4,compare,encoded,fingerprint,keyed,load,
                     require,sha,table)
from intake import gate,platform,scan

OUTPUT=HERE/'pilot'
ARMS=('old','reference','maintenance')


def inspect_case(i):
    root=PRIVATE/'cases'/i
    packet=load(root/'packet.bulk.json')
    t=keyed(V4/'tasks.csv')[i]
    checks=packet['profiles']['baseline']['checks']
    roles={r['scenario_id']:r['role'] for r in load(V4/'scenarios.csv') if r['a_id']==i}
    require(roles.keys()==checks.keys(),'missing registered checks')
    delta={k:v['sha256'] for k,v in packet['change'].items()}
    origin=gate.checked(root,packet['change_origin'],True)
    require(origin['changed']==delta and origin['human_review']=='pending','maintenance origin')
    rows=[]
    expected=keyed(EX/'p5/compile/scenarios.csv','scenario_id')
    active=packet['profiles']['baseline']['environment']['features']
    calibration=gate.checked(root,packet['profiles']['baseline']['calibration'],True)
    trace=gate.checked(root,calibration['read_trace'],True)
    require(trace['maintenance_change']==delta and calibration['read_files']==delta,'calibration scope')
    for sid,role in sorted(roles.items()):
        arms={}
        for arm in ARMS:
            digest=t['reference_sha256' if arm=='reference' else 'source_sha256']
            runs=[]
            for n in [1,2,3]:
                d=PRIVATE/'type-checks'/sid/arm/str(n)
                r=load(d/'receipt.json')
                require(sha((d/'receipt.json').read_bytes())==trace['arm_receipts'][arm][sid][n-1],
                        'calibration receipt changed')
                require(r['archive']==digest and (r['a_id'],r['scenario_id'],r['side'],r['round'])==(i,sid,arm,n)
                        and r['client']==checks[sid]['client']['sha256'] and r['matched'] is True
                        and r['profile']==platform()['platform_sha256'] and r['active']==active,'endpoint identity')
                for name,h in r['evidence'].items():
                    require(Path(name).name==name and (d/name).resolve()==d/name and sha((d/name).read_bytes())==h,
                            'changed raw evidence')
                files=load(d/'compiler-inputs.json')
                require(r['compiler_inputs']==fingerprint(files) and r['lock']==sha((d/'Cargo.lock').read_bytes()),
                        'compiler inputs or lock drift')
                if arm=='maintenance':
                    require(r['change']==delta and all(files.get(n)==v for n,v in delta.items()),'unread change')
                if role=='compile_target':
                    require('miri.stdout' not in r['evidence'],'compiler-only contract cannot be executed')
                    s=expected[sid]
                    codes=[] if arm=='old' else [s['diagnostic']]*int(s['diagnostics_per_round'])
                    count=0 if arm=='old' else int(s['primary_positions_per_round'])
                    require(r['exit_code']==(0 if arm=='old' else 101) and
                            r['error_codes']==codes and r['primary']==count,'contract mismatch')
                else:
                    require(r['normal_exit']==r['exit_code']==0 and 'miri.stdout' in r['evidence'],'normal check failed')
                runs.append(r)
            if arm!='maintenance':
                wrap=gate.checked(root,checks[sid][arm],True)
                require(gate.checked(root,wrap['evidence'],True)['rows']==runs,'unbound observation')
            arms[arm]=runs
        for a,b,c in zip(*(arms[x] for x in ARMS)):
            require(a['lock']==c['lock'] and a['evidence']['Cargo.toml']==c['evidence']['Cargo.toml']
                    and a['compiler_inputs']!=c['compiler_inputs']==b['compiler_inputs'],'source isolation failed')
            if role!='compile_target':
                require(len({r['evidence']['miri.stdout'] for r in (a,b,c)})==1,'inconsistent output')
        rows.append(dict(a_id=i,scenario_id=sid,role=role,profile='baseline',old=3,reference=3,source_only=3,
                    agreement='yes',compiler_only='yes' if role=='compile_target' else 'no',
                    source_changes=len(delta),changed_files_read=len(delta),old_lock_preserved='yes',
                    human_review='pending'))
    return rows


def result():
    rows=[]
    report=scan()
    live=keyed(report['rows'])
    for i in ['A-119','A-075']:
        require(live[i]['technical'],'macOS preflight incomplete')
        rows.extend(inspect_case(i))
    stats=Counter()
    for n in (1,2):
        runtime=load(PRIVATE/f'runtime-{n}/redacted.json')
        compile_side=load(PRIVATE/'compile-rechecks.json')[n-1]
        for entry in runtime['rows']+compile_side['rows']:
            require(entry['matched'] and entry['a_id'] in ('A-062','A-074','A-075','A-119'),'unexpected rerun')
            stats[entry['a_id']]+=1
    require(stats=={'A-119':8,'A-075':8,'A-062':24,'A-074':24},'rerun drift')
    return {OUTPUT/'contracts.csv':table(rows),OUTPUT/'rechecks.json':encoded(dict(
        new_contract_observations=sum(x['old']+x['reference']+x['source_only'] for x in rows),
        production_views=sum(x['role']=='compile_target' for x in rows),repeated_legacy_normal_observations=stats,
        scope='M01 and early A-074 normal controls',technical_only=['A-075','A-119'],
        runtime_target_executions=0))}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    compare(result(),a.create)
    print('Verified 63 three-arm observations and 64 repeated normal checks. No approval inferred.')
