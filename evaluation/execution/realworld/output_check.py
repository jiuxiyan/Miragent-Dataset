"""Reconcile ordinary-client output with the pre-existing, separately reproducible driver probe."""
from source_records import *
from field_probe import TRIALS,OBS,normal
from enrol import admitted
import observer_output as driver

PROOF=ROOT/'P5.71/output'
def inspect_outputs():
    marker,trial=driver.experiment()
    require(trial==load(EX/'continuation/P5.44/driver-probe.json') and
            len(marker)==113 and sha(marker)==driver.PREFIX,'observer not reproducible')
    links=[]
    for r in admitted(114):
        i=r['a_id']
        if r['endpoints']['old']['mode']!='ordinary':
            continue
        for prev in sorted(OBS[i],key=lambda p:(p['side'],p['run'])):
            side=prev['side']
            e=r['endpoints'][side]
            before=original_bytes(normal.OUT/prev['run']/i/side/'public-miri.stdout')
            now=original_bytes(TRIALS/i/side/'run.stdout')
            require(sha(before)==prev['stdout_sha256']==e['expect'] and
                    sha(now)==e['observed'] and e['client']==prev['client_sha256'],'stale output')
            result='different'
            if now==before:
                result='exact'
            elif now and not now.startswith(marker) and before==marker+now:
                result='verified_driver_prefix'
            links.append(dict(a_id=i,side=side,run=prev['run'],historical=sha(before),native=sha(now),
                              previous_bytes=len(before),native_bytes=len(now),status=result,
                              prefix_sha256=sha(marker) if result=='verified_driver_prefix' else ''))
    return trial,links

def render(test,links):
    require(test==load(EX/'continuation/P5.44/driver-probe.json') and sum(
        s['length']==113 and s['prefix']==driver.PREFIX and s['rustc'] and not s['miri'] for s in test['matrix']
    )==1,'unmatched diagnostic')
    cases=[r for r in admitted(114) if r['endpoints']['old']['mode']=='ordinary']
    expect=[(r['a_id'],q['side'],q['run']) for r in cases for q in
            sorted(OBS[r['a_id']],key=lambda x:(x['side'],x['run']))]
    require([(r['a_id'],r['side'],r['run'])for r in links]==expect,'prior coverage')
    result=[]
    for r in cases:
        i=r['a_id']
        matched=[v for v in links if v['a_id']==i]
        for v in matched:
            e=r['endpoints'][v['side']]
            after,prior=int(v['native_bytes']),int(v['previous_bytes'])
            require(v['historical']==e['expect']and v['native']==e['observed'] and
                    v['status']in ('exact','verified_driver_prefix','different') and
                    (v['historical']==v['native'])==(v['status']=='exact') and
                    (v['prefix_sha256']==driver.PREFIX and after>0 and prior-after==113
                     if v['status']=='verified_driver_prefix' else not v['prefix_sha256']) and
                    (prior==after or v['status']!='exact'),'output mismatch')
        status={s['status']for s in matched}
        equal=len({q['native'] for q in matched})==1
        result.append(dict(a_id=i,observations=len(matched),native_pair_equal=equal,
            agreement='unresolved' if 'different' in status or not equal else
            'raw' if status=={'exact'} else 'driver_only',
            primary_result=r['primary'],raw_preserved=True))
    info=dict(ordinary=len(result),comparisons=len(links),agreement=dict(Counter(r['agreement'] for r in result)),
              same_native_pair=sum(r['native_pair_equal']for r in result),
              original_changes=0,new_historical_runs=0,probe_runs=len(test['matrix']))
    return {'probe.json':encoded(test),'links.csv':table(links),'cases.csv':table(result),'summary.json':encoded(info)}

def verify(private=False,create=False):
    require(not create or private,'controlled observation required')
    values=inspect_outputs() if private else (load(PROOF/'probe.json'),load(PROOF/'links.csv'))
    compare({PROOF/k:b for k,b in render(*values).items()},create)
    return load(PROOF/'summary.json')

if __name__=='__main__':
    opt=argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--private',action='store_true')
    opt.add_argument('--create',action='store_true')
    a=opt.parse_args()
    print(verify(a.private,a.create))
