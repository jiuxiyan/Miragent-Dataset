"""Measure original role coverage by distinct nonempty digests. Do not expose diagnostic text."""
from source_records import *
import reader
STAGE=ROOT/'P5.71/materials'
ROLES={'run_logs':'raw_run_log','diagnostic_reports':'miri_ub_report','functional_tests':'functional_test',
       'fixed_arm_records':'fixed_arm_raw_evidence','audit_records':'audit_or_receipt'}
LEGACY={'diagnostic_reports':'ub_log_hashes','functional_tests':'functional_hashes',
        'fixed_arm_records':'fixed_arm_hashes'}

def scan():
    used=set()
    rows=[]
    for i in ordered():
        index=original(i)
        values={name:sorted({r['sha256']for r in index['members'] if role in r['roles'] and r['sha256']!=EMPTY})
                for name,role in ROLES.items()}
        for h in set().union(*values.values())-used:
            require(len(blob(h))>0,'missing source object')
            used.add(h)
        rows.append(dict(a_id=i,**{k:len(v)for k,v in values.items()},role_set=fingerprint(values)))
    return rows

def render(rows):
    require([r['a_id']for r in rows]==ordered(),'origin role inventory changed')
    counts=Counter()
    sums=Counter()
    joint=Counter()
    for r in rows:
        i=r['a_id']
        require(reader.is_digest(r['role_set']) and all(int(r[k])==int(REGISTER[i][old])
                 for k,old in LEGACY.items()),'role count changed')
        for name in ROLES:
            v=int(r[name])
            require(v>=0,'negative count')
            counts[name]+=bool(v)
            sums[name]+=v
        if int(r['diagnostic_reports']):
            joint['diagnosis_and_log']+=bool(int(r['run_logs']))
            joint['diagnosis_and_functional_test']+=bool(int(r['functional_tests']))
            joint['diagnosis_and_fixed_arm']+=bool(int(r['fixed_arm_records']))
            joint['all_four']+=all(int(r[k])>0 for k in list(ROLES)[:4])
    return {'role-coverage.csv':table(rows),'summary.json':encoded(dict(cases=len(rows),with_role=dict(counts),
            sum_of_within_case_counts=dict(sums),joint=dict(joint),additional_repair_credit=0))}

def verify(private=False,create=False):
    require(not create or private,'controlled evidence required')
    rows=scan()if private else load(STAGE/'role-coverage.csv')
    compare({STAGE/k:b for k,b in render(rows).items()},create)
    return load(STAGE/'summary.json')
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--private',action='store_true')
    ap.add_argument('--create',action='store_true')
    a=ap.parse_args()
    print(verify(a.private,a.create))
