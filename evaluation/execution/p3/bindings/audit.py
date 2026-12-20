"""Read historical evidence, including omitted Cargo views. No builds, extraction, or network."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
REPO = E.parent
RUN = E / 'results/macos-arm64'
sys.path.insert(0, str(E))
from project_audit import inspect_project, tomllib, _deps

RUNTIME = ['A-' + n for n in '065 118 007 019 073 117 005 036 020 068 008 042 084'.split()]
COMPILE = {'A-075': '0173', 'A-078': '0174', 'A-082': '0175', 'A-119': '0172'}
ARCHIVE_HASH = '24f083d11b8824dbfae876872dc5229a775381befa9f8d69ebf7eefd1f9e1f6a'
PART_HASH = 'dfc272c07da25e130f712c8da4beb8afc2dbd932140a18964308822e688cc010'


def check(test, message='evidence mismatch'):
    if not test:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def lines(path):
    return [json.loads(s) for s in path.read_text(encoding='utf8').splitlines()]


def index(rows, key='a_id'):
    result = {row[key]: row for row in rows}
    check(len(rows) == len(result), 'duplicate identity')
    return result


def read_pinned(p, digest):
    check(not p.is_symlink() and p.is_file(), 'missing archive or object')
    value = p.read_bytes()
    check(sha(value) == digest, 'input SHA-256 mismatch')
    return value


def toml(b):
    return tomllib.loads(b.decode('utf-8-sig'))


def bundle(materials):
    path = materials / 'inventory-and-report/Miragent-Recovery-Archive-Index.csv'
    read_pinned(path, ARCHIVE_HASH)
    archive = index(csv_rows(path), 'artifact_id')
    volume = archive['ART-0381']['delivery_volume']
    data = read_pinned(materials / 'materials' / volume, PART_HASH)
    outer = ZipFile(io.BytesIO(data))

    def open_original(num):
        info = archive['ART-' + num]
        check(info['delivery_volume'] == volume)
        blob = outer.read(info['delivery_member'])
        check(sha(blob) == info['sha256'])
        inner = ZipFile(io.BytesIO(blob))
        check(len(set(inner.namelist())) == len(inner.infolist()), 'duplicate ZIP key')
        return inner
    return open_original


def private_index(private, ep):
    aid = ep['a_id']
    doc = json.loads((private / 'cases' / aid / 'index.json').read_bytes())
    for field in ('case_id', 'source_sha256', 'reference_sha256'):
        check(doc[field] == ep[field], aid + ' index mismatch')
    raw = {}
    for obj in doc['members']:
        h = obj['sha256']
        check(re.fullmatch('[0-9a-f]{64}', h))
        if h not in raw:
            raw[h] = read_pinned(private / 'objects' / h[:2] / h, h)
    # Check actual source and reference releases independently of the archive titles.
    for where, ver, field in ((REPO / 'Miragent-A120/cases' / aid / 'source', 'version', 'source_sha256'),
                              (REPO / 'reference', 'reference_endpoint', 'reference_sha256')):
        read_pinned(where / (ep['crate'] + '-' + ep[ver] + '.crate'), ep[field])
    return doc, raw


def baseline(ep, old, ref):
    aid = ep['a_id']
    check(old['a_id'] == ref['a_id'] == aid and ref['case_id'] == ep['case_id'])
    check(old['archive_sha256'] == ref['archive_sha256'] == ep['source_sha256'])
    check(ref['reference_endpoint'] == ep['reference_endpoint'] and
          ref['reference_sha256'] == ep['reference_sha256'] and ref['version'] == ep['version'])
    check(old['role'] == 'legal_control_only' and ref['role'] == 'reference_legal_control_only')
    check(all(old[k] == ref[k] for k in ('tools','control_sha256','project','profile','seed',
                                          'rustflags','miriflags','expected_stdout')))
    check(old['exit_code'] == 0 and old['matched'] and
          old['stdout'] == ref['baseline_stdout'] == ref['expected_stdout'] + '\n')
    folder = REPO / 'Miragent-A120/cases' / aid / 'harness-original' / old['project']
    check(re.fullmatch(r'src/(?:bin/)?[\w-]+\.rs', ref['source']))
    read_pinned(folder / ref['source'], old['control_sha256'])
    lock = folder / 'Cargo.lock'
    if not lock.is_file():
        check(aid in ('A-073', 'A-117'))
        lock = E / 'locks' / aid / old['project'] / 'Cargo.lock'
    body = read_pinned(lock, ref['old_lock_sha256'])
    # This baseline used a copy of the old harness with only the subject version changed.
    before = toml(body)
    target, = [x for x in before['package'] if x['name'] == ep['crate']]
    check(target['version'] == ep['version'])
    target['version'] = ep['reference_endpoint']
    updated = body.replace(('version = "' + ep['version'] + '"').encode(),
                           ('version = "' + ep['reference_endpoint'] + '"').encode())
    check(toml(updated) == before and sha(updated) == ref['lock_sha256'])
    status = ref['status']
    codes = [ref[k+'exit_code'] for k in ('metadata_', 'check_', '')]
    check(codes == {'matched':[0,0,0], 'compile_failed':[0,101,None],
                    'metadata_blocked':[101,None,None]}[status])
    check(ref['matched'] == (status == 'matched') and
          (status != 'matched' or ref['stdout'] == old['stdout']))
    return status


def project(z, folder, ep):
    name = folder + '/Cargo.toml'
    blob = z.read(name)
    lock = folder + '/Cargo.lock'
    pin = z.read(lock) if lock in z.namelist() else None
    report = inspect_project(ep, blob, pin, folder)
    dep, = list(_deps(toml(blob), ep['crate']))
    # Compare checks and support files as opaque bytes. No source text enters the report.
    sources = {n[len(folder)+1:]:sha(z.read(n)) for n in z.namelist()
               if n.startswith((folder+'/src/', folder+'/tests/')) and n.endswith('.rs')}
    check(sources, 'empty Rust project')
    return report['binding'], sources, dep, pin, blob


def legacy_pairs(z, ep, old_projects, ref):
    aid = ep['a_id']
    compared = 0
    locked = 0
    ctrl_match = None
    paired = 0
    for row in old_projects:
        root = 'harness/' + row['original_package']
        check(root.endswith('-old'))
        arm, files, dep, lock, body = project(z, root, ep)
        other, next_files, newdep, newlock, nextbody = project(z, root[:-3] + 'new', ep)
        check(sha(body) == row['original_manifest_sha256'])
        check((sha(lock) if lock else None) == row['lock_sha256'])
        original = REPO / 'Miragent-A120/cases' / aid / 'harness-original' / row['project']
        for f in row['src_files']:
            read_pinned(original / f, files[f])
        check((arm, other) == (('old_hint','reference_hint') if aid in ('A-073','A-117')
                               else ('old','reference')))
        for field in ('features','default-features'):
            check(dep.get(field) == newdep.get(field))
        if lock and newlock:
            locked += 1
        else:
            check(lock is None and newlock is None)
            patch = toml((E/'locks'/aid/row['project']/'Cargo.lock').read_bytes())['package']
            check(len(patch) == 2 and any(x['name'] == ep['crate'] and x['version'] == ep['version']
                                           for x in patch) and not any('source' in x for x in patch))
        if aid == 'A-008' and row['project'] != ref['project']:
            check(dep.get('features') == ['uninit'])
        paired += 1
        compared += int(files == next_files)
        if ref['project'] == row['project']:
            ctrl_match = ref['control_sha256'] == next_files.get(ref['source'])
            if aid == 'A-008':
                check(not dep.get('features') and dep.get('default-features',True))
            if aid == 'A-020':
                check('bytemuck' in toml(nextbody)['patch']['crates-io'])
                check(any(x['name']=='bytemuck' and x['version']=='1.2.0' and not x.get('source')
                          for x in toml(newlock)['package']))
            if aid == 'A-068':
                check(any(x['name']=='loom' and x['version']=='0.7.3' and x.get('source')
                          for x in toml(newlock)['package']))
    check(paired and ctrl_match is (aid != 'A-036'), aid+' control identity')
    return paired, locked, compared


def incident_rows(ep, doc, raw, z, key):
    out = Counter()
    for obj in doc['members']:
        name = obj['member']
        if obj['artifact_id'] != 'ART-'+key or 'raw_run_log' not in obj['roles'] or not name.endswith('.log'):
            continue
        log = raw[obj['sha256']]
        check(z.read(name) == log)
        code = int(z.read(name[:-3]+'rc').decode().strip().removeprefix('rc='))
        profile = re.search(r'(debug|release)\.log$', name).group(1)
        side = 'ref' if obj['fixed_arm'] else 'old'
        check(('-new-' if side=='ref' else '-old-') in PurePosixPath(name).name)
        if b'error: Undefined Behavior' in log:
            kind = 'ub'
        elif re.search(br'error\[E[0-9]+\]', log):
            kind = 'compile_reject'
        elif b'error:' in log and b'aborting due to' in log:
            kind = 'compiler_diagnostic_no_code'
        elif b'panicked' in log:
            kind = 'panic'
        else:
            kind = 'other_failure' if code else 'rc0'
        check((kind == 'rc0') == (code == 0))
        out[profile, side, kind] += 1
    check(out, ep['a_id'] + ' missing historical logs')
    return out

def extra_matrix(ep, doc, z, ref):
    aid = ep['a_id']
    projects = {}
    for name in z.namelist():
        if name.startswith('runtime/') and name.endswith('/Cargo.toml') and name.count('/')==2:
            projects[name.split('/')[1]] = project(z, name[:-11], ep)
    check(len({tuple(sorted(p[1].items())) for p in projects.values()})==1)
    versions = {ep['version']:'old', ep['reference_endpoint']:'ref'}
    counts = Counter()
    if aid == 'A-042':
        check('safe-decode' in ref['features'] and len(projects)==4)
        summary = json.loads(z.read('evidence/formal-matrix/formal-matrix-summary.json'))
        check(summary['case_id']==ep['case_id'] and summary['counts']['miri_runs']==24)
        seen = set()
        for name in z.namelist():
            if not name.startswith('evidence/formal-matrix/miri/') or not name.endswith('/result.json'):
                continue
            data = json.loads(z.read(name))
            tag = data['project']
            side = versions[tag.rsplit('-',1)[1]]
            arm, _, dep, pin, _ = projects[tag]
            check(pin and arm == ('old' if side=='old' else 'reference'))
            mode = 'feature_on' if 'safe-decode' in dep['features'] else 'feature_off'
            check(not data['weakening_flags_used'])
            run=(tag,data['bin'],data['round'])
            check(run not in seen)
            seen.add(run)
            for stream in ('stdout','stderr'):
                check(z.read(name[:-11]+stream+'.txt') == data[stream].encode())
            ub = data['combined_contains_undefined_behavior']
            check(ub == ('error: Undefined Behavior' in data['stderr']))
            check(data['returncode'] == int(ub))
            counts[mode,side,'ub' if ub else 'rc0'] += 1
        check(len(seen)==24 and counts['feature_off','old','ub']==6)
    else:
        check(len(projects)==2 and sorted(p[0] for p in projects.values())==['old','reference'])
        data=json.loads(z.read('evidence/b214-formal-miri-matrix.json'))
        check(data['case_id']==ep['case_id'] and len(data['results'])==16)
        logs = {o['sha256'] for o in doc['members'] if 'raw_run_log' in o['roles']}
        seen = set()
        for row in data['results']:
            check(row['log_sha256'] in logs and row['expected_met'] and not data['weakening_flags_used'])
            k = row['version'], row['binary'],row['repetition']
            check(k not in seen)
            seen.add(k)
            check((row['exit_code']==0) == (row['classification']=='clean_rc0'))
            counts['default',versions[row['version']],'ub' if row['exit_code'] else 'rc0'] += 1
        check(counts['default','old','ub']==5 and counts['default','ref','rc0']==8)
    return counts


def compiler(ep, doc, raw, z, key):
    """Separate formal summaries from probes and superseded attempts."""
    aid = ep['a_id']
    paths = {x['member']:x['sha256'] for x in doc['members'] if x['artifact_id']=='ART-'+key}
    summaries = ('compile-differential-summary.json','miri-semantic-summary.json',
                 'cross-thread-witness-summary.json')
    totals = Counter()
    seen = set()
    tests = Counter()
    sides = defaultdict(set)
    for n, h in paths.items():
        if n.endswith('/Cargo.toml') and ('harness' in n or 'compile-negative' in n):
            parent = n[:-11]
            arm, files, dep, lock, body = project(z,parent,ep)
            check(sha(body)==h and sha(lock)==paths[parent+'/Cargo.lock'])
            check(arm in ('old','reference'))
            optin = aid=='A-119' and 'optin' in parent
            if optin:
                check(arm=='reference' and dep.get('features'))
            sides['optin' if optin else arm].add(tuple(sorted(files.items())))
    check(sides['old']==sides['reference'] and len(sides['old'])==(2 if aid=='A-119' else 3))
    if aid=='A-119':
        check(len(sides['optin'])==1 and sides['optin'] < sides['reference'])
    for name,h in paths.items():
        if not name.endswith(summaries):
            continue
        check(sha(z.read(name))==h)
        data=json.loads(raw[h])
        semantic = name.endswith('miri-semantic-summary.json')
        for run in data.get('runs', data.get('receipts')):
            label, rnd = run['label'],run['round']
            check(rnd in (1,2,3) and (label,rnd) not in seen)
            seen.add((label,rnd))
            old = 'vulnerable' in label
            opt = 'optin' in label
            side = 'old' if old else 'ref'
            check(old or 'fixed' in label)
            check(not run['timed_out'] and not run['native_candidate_execution'])
            if 'version' in run:
                check(run['version']==ep['version' if old else 'reference_endpoint'])
            suffix = ('/'+run['name']+'.stderr' if 'name' in run
                      else f'/compile-differential-runs/round-{rnd}/{label}/stderr.txt')
            match, = [n for n in paths if n.endswith(suffix) and paths[n]==run['stderr_sha256']]
            check(paths[match]==run['stderr_sha256'])
            stderr=raw[paths[match]]
            if semantic:
                check(run['returncode']==0 and run['interpreter_only'])
                check(b'error: Undefined Behavior' not in stderr)
                check(paths[match[:-6]+'stdout']==run['stdout_sha256'])
                n = run['semantic_control_test_count']
                check((str(n)+' passed; 0 failed').encode() in raw[run['stdout_sha256']])
                if aid=='A-082':
                    check(run['borrow_tracking'].startswith('disabled') and
                          run['leak_check'].startswith('disabled') and
                          run['provenance_mode'].startswith('permissive'))
                totals['semantic_'+side]+=1
                tests[side]+=n
            else:
                codes=re.findall(br'error\[(E\d+)\]',stderr)
                if old or opt:
                    check(run['returncode']==0 and not codes)
                    totals['ref_optin_accept' if opt else 'old_accept']+=1
                else:
                    check(run['returncode']==101 and set(codes)=={b'E0277'})
                    if 'e0277_count' in run:
                        check(run['e0277_count']==len(codes))
                    totals['ref_reject']+=1
    if aid=='A-082':
        probes=[o for o in doc['members'] if 'miri_ub_report' in o['roles']]
        check(len(probes)==1 and 'probe-' in probes[0]['member'] and
              b'error: Undefined Behavior' in raw[probes[0]['sha256']])
    check(totals['old_accept']==totals['ref_reject']==(3 if aid=='A-119' else 6))
    check(totals['ref_optin_accept']==(3 if aid=='A-119' else 0))
    check(totals['semantic_old']==totals['semantic_ref']==3)
    check(tests['old']==tests['ref'])
    return dict(a_id=aid, scenario_pairs=totals['old_accept']//3,
                old_accept=totals['old_accept'], reference_diagnostic_reject=totals['ref_reject'],
                reference_optin_accept=totals['ref_optin_accept'],
                historical_legal_old_runs=totals['semantic_old'],
                historical_legal_reference_runs=totals['semantic_ref'],
                historical_test_executions_per_side=tests['old'],
                weakened_semantics=aid=='A-082', excluded_probe_with_ub=int(aid=='A-082'))


def csv_bytes(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode('utf8')


def collect(private, materials):
    endpoints = index(csv_rows(E/'data/endpoints.csv'))
    projects = lines(E/'data/projects.jsonl')
    legal = index(lines(RUN/'controls.jsonl')+lines(RUN/'extra-controls.jsonl'))
    refs = index(lines(RUN/'reference-controls.jsonl'))
    b = bundle(materials)
    harness, logs = b('0381'), b('0377')
    facts, history, track = [],[],[]
    for aid in RUNTIME + list(COMPILE):
        ep = endpoints[aid]
        doc,raw = private_index(private,ep)
        common = dict(a_id=aid, old_version=ep['version'],reference_endpoint=ep['reference_endpoint'],
                      verified_objects=len(raw), index_sha256=sha((private/'cases'/aid/'index.json').read_bytes()))
        if aid in COMPILE:
            key=COMPILE[aid]
            track.append({**common,**compiler(ep,doc,raw,b(key),key)})
            continue
        status = baseline(ep,legal[aid],refs[aid])
        counts=Counter()
        if aid in ('A-042','A-084'):
            counts=extra_matrix(ep,doc,b('0183' if aid=='A-042' else '0313'),refs[aid])
            pairs=locked=2 if aid=='A-042' else 1
            equal=pairs
        else:
            pairs,locked,equal=legacy_pairs(harness,ep,[p for p in projects if p['a_id']==aid],refs[aid])
            if aid=='A-008':
                summary=json.loads(logs.read('evidence/b248-compact-arena-gonogo-receipt.json'))
                cells = [x for x in summary['checks'] if x['check'].startswith('matrix ')]
                check(len(cells)==8 and all(x['ok'] for x in cells))
                check(Counter(x['detail'] for x in cells)=={'rc=0':6,'rc=1':2})
                for field in ('source_sha256','reference_sha256'):
                    check(any(x['detail']==ep[field] for x in summary['checks']))
                check(summary['crate_name']==ep['crate'] and
                      summary['version_pair']==ep['version']+' -> '+ep['reference_endpoint'])
                check([summary[k] for k in ('matrix_cells','ub_cells_vulnerable_arm',
                      'ub_cells_fixed_arm','checks_failed')]==[8,2,0,0])
            else:
                key={'A-065':'0373','A-118':'0370'}.get(aid,'0377')
                counts=incident_rows(ep,doc,raw,logs if key=='0377' else b(key),key)
        facts.append(dict(**common,original_project_pairs=pairs,
                          pairs_with_both_original_locks=locked,identical_source_sets=equal,
                          baseline_reference_legal=status,historical_rows_checked=sum(counts.values()),
                          summary_only=aid=='A-008'))
        for (mode,side,result),n in sorted(counts.items()):
            history.append(dict(a_id=aid,configuration=mode,side=side,result=result,records=n))
    return {'runtime.csv':csv_bytes(facts),'historical.csv':csv_bytes(history),'compile.csv':csv_bytes(track)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',type=Path,default=REPO.parent/'Miragent-A120-private')
    p.add_argument('--materials',type=Path,default=REPO/'Miragent-Recovered-All-Materials')
    p.add_argument('--write',action='store_true')
    opts=p.parse_args()
    outputs=collect(opts.private,opts.materials)
    for name,value in outputs.items():
        path=HERE/name
        if opts.write:
            path.write_bytes(value)
        else:
            check(path.read_bytes()==value, 'snapshot drift: '+name)
    print('Checked 13 runtime and 4 compile-track records. No executions.')

