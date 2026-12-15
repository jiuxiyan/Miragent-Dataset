"""Keep every complete superseded attempt alongside the selected repeat series."""
import argparse
from collections import Counter
from catalog import HERE, load, queue, require, compare, table, encoded
from observations import OUT, inspect


def prior(phase,private,create=False):
    base=HERE/'batches'/phase
    spec=load(base/'scope.json')
    chosen={(i,run) for i,runs in spec['checks'].items() for run in runs}
    candidates=spec.get('prior',{})
    pairs={(i,v) for i,vs in candidates.items() for v in vs}
    require(spec['phase']==phase and not chosen.intersection(pairs) and
            set(candidates)<={i for i,r in queue().items() if r['phase']==phase},'unexpected discarded observation')
    if private:
        cfg=load(HERE/'baseline.json')['environment']
        seen={(folder.name,run.name) for run in OUT.glob('b'+phase[3:]+'*') for folder in run.glob('A-*')}
        require(seen==chosen|pairs,'missing or unchecked run '+str(seen^(chosen|pairs)))
        rows=[r for i,v in sorted(pairs) for side in ('old','reference') for r in inspect(i,v,side,cfg)]
    else:
        require(not create,'need original receipts')
        rows=load(base/'prior.csv') if pairs else []
    keys={(x['a_id'],x['run'],x['side'],x['role']) for x in rows}
    require(len(keys)==len(rows) and keys=={(i,v,s,k) for i,v in pairs for s in ['old','reference']
                                             for k in ['public','private']},'unaccounted run')
    if rows:
        report=dict(cases=len(candidates),checks=len(rows),compile=Counter(r['compile'] for r in rows),
                    miri=Counter(r['miri'] for r in rows))
        compare({base/'prior.csv':table(rows),base/'prior.json':encoded(report)},create)
        print(phase,report)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--phase')
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    args=ap.parse_args()
    for f in sorted((HERE/'batches').glob('P5.*/scope.json')):
        if not args.phase or f.parent.name==args.phase:prior(f.parent.name,args.private,args.create)
