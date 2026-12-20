"""Read already completed, controlled calibration receipts. Publish counts only."""
import csv
import hashlib
import io
import json
from pathlib import Path

FROZEN = {
    'miri_dataset_manifest_v1.json': '06f866b9767e4eab7c1620847470696ebdc8de4a1d08350a98e4e158874f8bf5',
    'oracle_census_v1.json': '63c8001572aabfc833e1c33e1fce676218e3c8a4bfebfe2cba7909b2fded0595',
    'oracle_validation_summary_v1.json': '3dfe3078957099509f0893435208c68be79806a0bb143de2d7cc1f9697863b12',
}
RUNNER = '123348f59527c8b71d4c411bf0de67dbfa6062c12554e8449bc18d54d77ad615'
REJECTIONS = ('test_failed', 'build_failed', 'miri_diagnostic', 'mixed')
RUNS = ('test_failed_runs', 'build_failed_runs', 'miri_diagnostic_runs')
FIELDS = ('case_id', 'sha256', 'tests', 'profiles', 'passed_profiles') + REJECTIONS + RUNS


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def classify(run):
    """Reject infrastructure failures and distinguish compilation from test failure."""
    require(run['status'] not in ('timeout', 'not_evaluable'), 'incomplete measurement')
    out, err = run['stdout_tail'], run['stderr_tail']
    code = run['returncode']
    if run['passed'] and run['status'] == 'pass' and code == 0:
        return 'pass'
    require(code in (1, 101) and not run['passed'], 'unexpected exit status')
    if 'test result: FAILED.' in out and 'panicked at' in err + out:
        return 'test_failed'
    if ('could not compile' in err and code == 101) or any(
            line.startswith('error[E') for line in err.splitlines()):
        return 'build_failed'
    if code == 1 and any(line.startswith((
            'error: Undefined Behavior:', 'error: abnormal termination:',
            'error: memory leaked:', 'error: the evaluated program deadlocked',
            'error: unsupported operation:')) for line in err.splitlines()):
        return 'miri_diagnostic'
    raise ValueError('unclassified control result')


def summarize(case, receipt, folder):
    cid = case['case_id']
    ref = receipt['reference']
    require(receipt['case_id'] == cid and receipt['passed'] is True, cid)
    require(sha((folder / 'reference_fix.rs').read_bytes()) == ref['source_sha256'], cid)
    require(sha((folder / 'semantic_tests.rs').read_bytes()) == ref['semantic_tests_sha256'], cid)
    require(sha((folder / 'case.toml').read_bytes()) == ref['case_config_sha256'], cid)
    n = ref['test_count']
    require((folder / 'semantic_tests.rs').read_text(encoding='utf-8').count('#[test]') == n > 0, cid)
    profiles = [(p['profile'], p['flags']) for p in ref['profiles']]
    require(len({p for p, _ in profiles}) == len(profiles) > 0, cid)
    require(ref['case_id'] == cid and ref['oracle_level'] == 'P' and ref['passed'], cid)
    for p in ref['profiles']:
        require(classify(p) == 'pass' and
                f'test result: ok. {n} passed; 0 failed; 0 ignored;' in p['stdout_tail'], cid)
    row = dict(case_id=cid, sha256=case['sha256'], tests=n, profiles=len(profiles),
               passed_profiles=len(profiles), **dict.fromkeys(REJECTIONS + RUNS, 0))
    mutants = receipt['mutants']
    require(len(mutants) == 4 and len({m['file'] for m in mutants}) == 4, cid)
    require(len({m['result']['source_sha256'] for m in mutants}) == 4, cid)
    for m in mutants:
        r = m['result']
        require(m['expected'] == 'fail' and not r['passed'] and m['expectation_met'], cid)
        require(r['source_sha256'] != ref['source_sha256'], cid)
        for key in ('case_id', 'test_count', 'semantic_tests_sha256', 'case_config_sha256', 'toolchain'):
            require(r[key] == ref[key], cid)
        require([(p['profile'], p['flags']) for p in r['profiles']] == profiles, cid)
        outcomes = set()
        for run in r['profiles']:
            label = classify(run)
            require(label != 'pass', cid)
            row[label + '_runs'] += 1
            outcomes.add(label)
        if len(outcomes) > 1:
            require(outcomes == {'miri_diagnostic', 'test_failed'}, cid)
        row[outcomes.pop() if len(outcomes) == 1 else 'mixed'] += 1
    return row


def controlled(root: Path, receipts: Path):
    """Only for maintainers with both the frozen private suite and raw receipts."""
    for name, digest in FROZEN.items():
        require(sha((root / 'manifests' / name).read_bytes()) == digest, name)
    require(sha((root / 'runner/evaluate.py').read_bytes()) == RUNNER, 'runner mismatch')
    manifest = json.loads((root / 'manifests/miri_dataset_manifest_v1.json').read_bytes())
    ids = {c['case_id'] for c in manifest['cases']}
    require(len(ids) == 423 and ids == {f.stem for f in receipts.glob('*.json')}, 'receipt membership')
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator='\n')
    writer.writeheader()
    for case in sorted(manifest['cases'], key=lambda c: c['case_id']):
        cid = case['case_id']
        raw = json.loads((receipts / (cid + '.json')).read_bytes())
        writer.writerow(summarize(case, raw, root / 'cases' / cid))
    return buf.getvalue().encode()
