"""Reconcile the first eighteen and verify separate non-scoring controls."""
import argparse
from collections import Counter
from catalog import (EX,HERE,PRIVATE,V4,compare,encoded,fingerprint,keyed,load,queue,require,sha,table)
from intake import scan
from normal import collect
BASE=HERE/'batches/P5.30'


def first():
    live=keyed(scan()['rows'])
    current=keyed(load(BASE/'cases.csv')+load(BASE.parent/'P5.29/cases.csv'))
    wanted=set(load(V4/'summary.json')['with_target_and_matched_controls'])
    rows=[]
    for i,r in queue().items():
        if i not in wanted:continue
        rec=live[i]
        if i in ('A-119','A-075'):
            require(rec['technical'],'lost technical records')
            proof='三组源码和编译输入已核，语义待审'
            mac='静态编译契约匹配'
        else:
            require(i=='A-062' or current[i]['public']==current[i]['private']=='matched','normal observations changed')
            proof='未完成单题工作树校准'
            mac='运行期目标证据未齐'
        require(not rec['signed'] and rec['handoff']=='none' and not rec['ready'],'new decision, recut needed')
        rows.append(dict(a_id=i,track=r['track'],batch=r['batch'],isolation_group=r['isolation_group'],
            also_check=r['also_check_usage'],v4_targets=r['v4_registered_targets'],mac_target=mac,
            normal_pair='matched',calibration=proof,open_issue=r['v4_open_review'],technical=rec['technical'],
            usage=rec['usage'],handoff=rec['handoff'],signed=rec['signed'],frozen='no'))
    require(len(rows)==18 and sum(x['technical'] for x in rows)==2,'priority coverage')
    return table(rows)


def supplementary(ids=('A-022','A-072','A-097'),series='aux30'):
    rows=[]
    for i in ids:
        for attempt in (series+'a',series+'b'):
            for side in ['old','reference']:
                d=PRIVATE/'secondary'/attempt/i/side
                r=load(d/'receipt.json')
                require((r['a_id'],r['side'],r['run'])==(i,side,attempt),'scope')
                require(sha((d/'Cargo.lock').read_bytes())==r['lock'] and
                        r['archive']==load(PRIVATE/'projects'/i/side/'result.json')['archive'],'source')
                require(r['mode']==('native_legal_only' if i in ['A-022','A-104'] else 'registry_legal_miri'),'mode')
                for role,b in collect(i).items():
                    c=r['results'][role]
                    require(c['client']==sha(b) and c['compile']==0,'wrong client')
                    a=(d/(role+'-run.stdout')).read_bytes()
                    e=(d/(role+'-run.stderr')).read_bytes()
                    require(sha(a)==c['stdout'] and sha(e)==c['stderr'],'changed supplementary evidence')
                    if i=='A-097':
                        require(c['run'] and b'Undefined Behavior' in e,'diagnostic drift')
                        state='held_diagnostic'
                    else:
                        require(not c['run'] and a.strip()==b'checked','normal behavior changed')
                        state='pass'
                    rows.append(dict(a_id=i,run=attempt,side=side,role=role,mode=r['mode'],
                                compile='pass',observation=state,receipt=fingerprint(c),scoring='no'))
    return table(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--create',action='store_true')
    a=p.parse_args()
    compare({BASE/'priority.csv':first(),BASE/'supplementary.csv':supplementary()},a.create)
    print('18 primary IDs reconciled, 24 supplementary records verified')
