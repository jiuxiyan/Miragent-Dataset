"""Verify public-control evidence. No Rust programs run in this checker."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
EVAL = HERE.parents[1]
sys.path.insert(0, str(EVAL))
from positive_pair import CONTROLS, prepare, META
from parent_manifest import endpoints
from stage import PKG, require, sha

RESULT = HERE / 'public.json'
COMMANDS = [META, ['cargo','check','--quiet','--locked','--offline','--bin','paired-control'],
            ['cargo','miri','run','--quiet','--locked','--offline','--bin','paired-control']]


def reduce_rows(source):
    result = []
    for line in source.read_bytes().splitlines():
        x = json.loads(line)
        require([s['command'] for s in x['phases']] == COMMANDS, 'wrong commands')
        for p in x['phases']:
            err = p.pop('stderr')
            p['stderr_sha256'] = sha(err.encode())
            p['warnings'] = sum(l.startswith('warning:') for l in err.splitlines())
        x['receipt_sha256'] = sha(line)
        result.append(x)
    return result


def check(rows, reference=None):
    _, table = endpoints()
    pairs = {(r['a_id'],r['side']):r for r in rows}
    require(len(rows)==4 and set(pairs)=={(cid,s) for cid in CONTROLS for s in ('old','reference')},
            'missing or repeated endpoint')
    with TemporaryDirectory() as tmp:
        for (cid,side),r in pairs.items():
            name,default,stdout,pinned = CONTROLS[cid]
            t=table[r['case_id']]
            v, h = ('version','source_sha256') if side=='old' else ('reference_endpoint','reference_sha256')
            require((cid,name,t[v],t[h])==(t['a_id'],r['crate'],r['version'],r['archive_sha256']), 'release')
            code=(EVAL/'adjudication/public-controls'/(cid+'.rs')).read_bytes()
            require(sha(code)==r['control_sha256']==pinned and r['expected_stdout']==stdout, 'control drift')
            require(r['role']=='additional_public_control' and r['profile']=='dev' and r['flags']==[]
                    and r['default_features'] is default and r['tools']==rows[0]['tools'], 'configuration')
            phases=r['phases']
            require([s['phase'] for s in phases]==['metadata','compile','control'] and
                    [s['command'] for s in phases]==COMMANDS and
                    all(type(s['exit_code']) is int and s['exit_code']==0 for s in phases), 'phase')
            require(r['matched'] is True and phases[-1]['stdout']==stdout+'\n','behavior')
            if side=='old' or reference:
                fn=f"{name}-{t[v]}.crate"
                path=PKG/'cases'/cid/'source'/fn if side=='old' else reference/fn
                cwd=prepare(Path(tmp)/cid,side,t[v],path,t[h],default,code)
                require(sha((cwd/'Cargo.lock').read_bytes())==r['lock_sha256'],'lock')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',type=Path,help='original positive_pair JSONL')
    ap.add_argument('--reference',type=Path)
    ap.add_argument('--create',action='store_true')
    a=ap.parse_args()
    if a.create:
        require(a.private and a.reference and not RESULT.exists(),'new result only')
        rows=reduce_rows(a.private)
        check(rows,a.reference)
        RESULT.write_text(json.dumps(rows,indent=2,sort_keys=True)+'\n')
    saved=json.loads(RESULT.read_bytes())
    check(saved,a.reference)
    if a.private:
        require(reduce_rows(a.private)==saved,'receipt mismatch')
    print('4/4 additional public control receipts verified')
