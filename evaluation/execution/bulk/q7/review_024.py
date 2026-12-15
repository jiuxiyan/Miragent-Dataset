"""Read only the case-specific index, archive metadata and stream digests."""
from collections import Counter, defaultdict
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('q2_check', HERE.parent/'q2'/'audit.py')
q2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q2)
check = q2.require
KEY = 'ART-0129'
ID = 'A-024'


def review():
    ep = q2.unique(q2.table(q2.E/'data/endpoints.csv'))[ID]
    doc, objects, _ = q2.evidence(ep)
    z = q2.archive(KEY)
    projects = {(p['binding'], x['root'].split('/isolated/')[0])
                for p in doc['projects'] for x in p['instances'] if x['artifact_id']==KEY}
    root = q2.single({r for side,r in projects})
    check({side for side,r in projects}=={'old','reference','variant'}, 'endpoint scope')
    files = [n for n in z.namelist() if n.startswith(root+'/')]
    members = [m for m in doc['members'] if m['artifact_id']==KEY]
    indexed = {(m['member'],m['sha256']) for m in members if 'audit_or_receipt' in m['roles']}
    logs = {(m['member'],m['sha256']) for m in members if 'raw_run_log' in m['roles']}
    by_name = defaultdict(list)
    for n in files:
        by_name[PurePosixPath(n).name].append(n)
    matrices, audits = [], set()
    for n,h in indexed:
        if n not in files or not n.endswith(('.jsonl','.json')):
            continue
        raw = z.read(n)
        check(q2.digest(raw)==h and h in objects, 'archive to object mismatch')
        if n.endswith('.jsonl') and len(raw.splitlines()) == 52:
            matrices.append([json.loads(x) for x in raw.splitlines()])
        elif n.endswith('.json'):
            obj=json.loads(raw)
            if isinstance(obj,dict) and obj.get('case_id')==ep['case_id'] and 'matrix_records' in obj:
                audits.add(raw)
    rows = q2.single(matrices)
    audit = json.loads(q2.single(audits))
    check(audit['matrix_records']==len(rows)==52 and audit['initial_reset_expectation_disproved']==1,
          'historical audit scope')
    records = defaultdict(list)
    paths = set()
    for r in rows:
        check(r['case_id']==ep['case_id'] and type(r['matched']) is bool, 'foreign or invalid row')
        path = q2.single(n for n in by_name[PurePosixPath(r['log']).name] if q2.digest(z.read(n))==r['sha256'])
        check((path,r['sha256']) in logs and path not in paths, 'missing or repeated log')
        paths.add(path)
        records[tuple(r[k] for k in ('phase','version','mode','binary','repeat','diagnostic_only','isolated'))].append(r)
    check(len(records)==audit['canonical_matrix_records']==51 and
          Counter(r['phase'] for r in rows)=={'execute':audit['runtime_executions'],'build':audit['build_records']}
          and Counter(r['outcome'] for r in rows)==audit['matrix_outcomes'] and not audit['log_hash_mismatches'],
          'phase total mismatch')
    a,b = q2.single(v for v in records.values() if len(v)>1)
    check(a['version']=='old' and a['phase']=='execute' and not a['diagnostic_only'] and
          a['matched'] is False and b['matched'] is True and
          sum(not r['matched'] for r in rows)==1 and a['expected'] != b['expected'] and
          a['sha256']!=b['sha256'] and all(a[k]==b[k] for k in ('command','exit','outcome')),
          'historical discrepancy changed')
    return dict(a_id=ID, archive=KEY, rows=len(rows), builds=audit['build_records'],
                executions=audit['runtime_executions'], distinct_keys=len(records), verified_log_paths=len(paths),
                unique_log_digests=len({r['sha256'] for r in rows}), expectation_mismatches=1,
                repeated_key_groups=1, recorded_outcome_changed=False, recorded_expectation_changed=True,
                status='阻塞', decision='hold', new_run=False)


if __name__ == '__main__':
    out = review()
    expected = (json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    p = HERE/'review_024.json'
    if '--create' in sys.argv:
        with p.open('xb') as f:
            f.write(expected)
    check(p.read_bytes()==expected, 'summary differs')
    print('A-024: 52 rows, 51 distinct keys, 1 historical expectation mismatch, still held.')
