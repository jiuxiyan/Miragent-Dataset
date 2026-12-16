"""Verify that the selected public clients work from the released configuration list."""
from source_records import *
from consume import TRIALS, ACCESS, RUNS, REFERENCE, PROTOCOL, identity, readback
import reader, measure, materials
REPORT=ROOT/'P5.71/consumer'
def verify(private=False,create=False):
    require(not create or private,'controlled receipts required')
    ids=ordered()
    base=RUNS/REFERENCE
    if private:
        require(load(base/'index.json')==dict(run=REFERENCE,ids=ids,protocol=PROTOCOL,
                selection=fingerprint([ACCESS[i]for i in ids])),'wrong application manifest')
        rows=[readback(base,i,s)for i in ids for s in SIDES]
        compare({base/'observations.csv':table(rows)})
    else:
        rows=load(REPORT/'observations.csv')
    require([(x['a_id'],x['side'])for x in rows]==[(i,s)for i in ids for s in SIDES] and
            len({r['receipt']for r in rows})==len(rows),'incomplete application observations')
    earlier={r['receipt']for r in load(measure.STORE_RESULTS/'attempts.csv')}
    for row in rows:
        i,s=row['a_id'],row['side']
        trial=TRIALS[i,s]
        require(all(row[k]==x for k,x in identity(i,s,trial).items())and row['at']>=trial['at']and
                reader.is_digest(row['receipt'])and row['receipt']not in earlier and
                row['outcome']=='match' and row['observed']==trial['observed'] and
                row['expected_native']==ACCESS[i]['observed_sha256'],'consumer result mismatch')
    proof=dict(run=REFERENCE,protocol=PROTOCOL,distinct_cases=len(ids),paired_normal_matches=len(ids),
               endpoints=len(rows),profiles=dict(Counter(v['selected_profile']for v in ACCESS.values())),
               input_digest=fingerprint([ACCESS[i]for i in ids]),observations=sha(table(rows)),new_cases=0,
               method_trials=0,repair_rate=None)
    compare({REPORT/'observations.csv':table(rows),REPORT/'summary.json':encoded(proof)},create)
    return proof
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    p.add_argument('--create',action='store_true')
    args=p.parse_args()
    print(verify(args.private,args.create))
