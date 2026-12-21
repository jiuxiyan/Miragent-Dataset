"""Offline v2 checks. All private inputs are data. No candidate or maintenance code is imported."""
from pathlib import Path
import collections
import re
import subprocess
import sys
import tempfile

import build
import common
import release
import scoring
from common import HERE, MIRI, check, digest, index, load, mark, packed, read, records, sha, table

ROOT = release.ROOT
TABLES = ('suite.json', 'tasks.jsonl', 'heldout.jsonl', 'versions.json', 'interfaces.json', 'requirements.csv',
          'admission.json', 'manifest.json')
PRIVATE_PATH = re.compile(rb'/(?:Users|private/var|home)/|[.]codex[/]|BEGIN (?:OPENSSH |RSA )?PRIVATE KEY')


def public_paths():
    paths = [MIRI / name for name in release.CODE] + [MIRI / 'README.md', HERE / 'test_scoring.py',
             common.ROOT / 'Miragent-Miri/README.md']
    for folder in (HERE, ROOT):
        for p in folder.rglob('*'):
            if p == ROOT / 'SHA256SUMS' or '__pycache__' in p.parts:
                continue
            check(not p.is_symlink(), 'publication symlink')
            if p.is_file():
                paths.append(p)
    return {p.relative_to(common.ROOT).as_posix(): p for p in sorted(set(paths))}


def digests():
    return ''.join('%s  %s\n' % (sha(read(p)), name) for name, p in public_paths().items()).encode()


def projected(folder):
    held = records(folder / 'heldout.jsonl')
    check([x['id'] for x in held] == sorted(x['id'] for x in held), 'catalog order')
    data = release.project(held, load(folder / 'versions.json'), load(folder / 'admission.json'),
                           load(folder / 'interfaces.json'))
    check(set(data) == set(TABLES) and all(read(folder / name) == raw for name, raw in data.items()),
          'projection differs from release inputs')
    return data


def public():
    check(digests() == read(ROOT / 'SHA256SUMS'), 'public file list or digest changed')
    projected(ROOT)
    meta = load(ROOT / 'manifest.json')
    check(meta['formal'] != meta['calibration'], 'calibration scope')
    q, _, _, _ = release.base_data()
    progress = index(table(ROOT / 'progress.zh.csv'))
    check(list(progress) == list(q) and all(progress[i]['state'] in common.STATES
          and all(progress[i][k] == q[i][k] for k in ('batch', 'track', 'seq', 'flags'))
          and progress[i]['ui'] == q[i]['ui_slots'] and progress[i]['group'] == q[i]['input_group'] for i in q),
          'review progress roster')
    check({i for i, r in progress.items() if r['state'] == 'accepted'} == set(load(ROOT / 'admission.json')),
          'published admission mismatch')
    with tempfile.TemporaryDirectory() as tmp:
        out = build.export(Path(tmp) / 'inputs')
        check(out['inventory_sha256'] == meta['inputs'] and out['files'] == 841, 'export inventory')
    isolation = load(ROOT / 'isolation.json')
    check(isolation['passed'] is True and isolation['unresolved_hits'] == 0 and isolation['visible_requirements'] == 409
          and isolation['exported'] == 841, 'isolation scope')
    return dict(meta, files=len(public_paths()), priority=sum(p['track'] == 'A' and p['state'] == 'accepted'
                                                               for p in progress.values()))


def tool_hash(vault):
    path = Path(vault) / 'formal-409/tools'
    files = {p.name: sha(read(p)) for p in sorted(path.glob('*.py')) if not p.name.startswith('test_')}
    check(files and all(n in files for n in ('f409measure.py', 'f409core.py', 'f409flow.py')), 'controlled tools missing')
    return mark(files)


def controlled(vault, legacy=None, deep=False):
    vault = Path(vault)
    ledger = vault / 'formal-409'
    check(tool_hash(vault) == load(ROOT / 'versions.json')['controlled'], 'controlled version differs')
    check(all(read(ledger / 'projection' / name) == read(ROOT / name) for name in TABLES), 'stale controlled projection')
    q, tasks, _, _ = release.base_data()
    events = records(ledger / 'progress.jsonl')
    current = {r['id']: r for r in events}
    progress = index(table(ROOT / 'progress.zh.csv'))
    check(current.keys() == q.keys() and all(current[i]['state'] == progress[i]['state'] for i in q), 'controlled ledger')
    admitted = load(ROOT / 'admission.json')
    held = index(records(ROOT / 'heldout.jsonl'))
    receipts = 0
    for i in q:
        folder = ledger / 'cases' / i
        contract = load(folder / 'contract.json')
        files = ['contract.json'] + [contract[k]['file'] for k in ('reference', 'inherited', 'keep')]
        for role in common.DRILL_ROLES:
            group = contract['drills'].get(role) or []
            files += [d['file'] for d in (group if isinstance(group, list) else [group])]
        check(all(Path(n).name == n for n in files), 'invalid file')
        check(mark({n: sha(read(folder / n)) for n in files}) == tasks[i]['contract'], 'legacy package changed ' + i)
        extension = ledger / 'extensions' / i
        stamp = mark({p.name: sha(read(p)) for p in extension.iterdir()}) if extension.is_dir() else None
        plan_hash = mark([tasks[i]['contract'], q[i]['entry_path'], stamp, held[i]['plans']])
        check(plan_hash == held[i]['contract'], 'evidence package changed ' + i)
        if stamp is not None:
            spec = load(extension / 'spec.json')
            check(spec['id'] == i and spec['class'] == held[i]['evidence_class']
                  and spec['input'] == tasks[i]['input_sha256'], 'extension mismatch ' + i)
        if i in admitted:
            path = ledger / 'accepted' / i / (admitted[i]['evidence'] + '.json')
            check(sha(read(path)) == admitted[i]['evidence'], 'admission proof ' + i)
            proof = load(path)
            check(proof['id'] == i and proof['contract'] == admitted[i]['contract']
                  and proof['rounds'] == ['r1', 'rebuild', 'sealed'] and proof['receipts'], 'admission detail')
            for rel, expected in proof['receipts'].items():
                file = vault / rel
                check(vault in file.resolve().parents and sha(read(file)) == expected, 'controlled evidence ' + i)
                receipts += 1
    if legacy is not None:
        check(isolation_scan(vault, legacy) == load(ROOT / 'isolation.json'), 'isolation record changed')
    result = dict(packages=len(q), admissions=len(admitted), receipts=receipts, isolation_rescanned=legacy is not None)
    if deep:
        result['regression'] = controlled_regression(ledger)
    return result


def controlled_regression(ledger):
    """The anchor receipt lives outside the store, emitted by the evaluator during execution."""
    run = load(ledger / 'regression.json')
    suite, held = release.release('calibration')
    check(run['suite'] == suite['suite'], 'regression is stale')
    check(re.fullmatch(r'[a-zA-Z0-9._-]+', run['run']), 'regression run')
    tag = run['run']
    pin = load(ledger / 'pins' / (tag + '.json'))
    check(pin['pin'] == run['pin'] and pin['store'] == tag, 'regression pin')
    history = load(ledger.parent / 'trials' / tag / 'history.json')
    trial = scoring.Round(history, suite, held)
    want = {r['id'] for r in table(release.QUEUE) if 'REF24' in r['flags'].split('|')}
    check(set(trial.submissions) == want and len(want) == 24, 'calibration roster')
    report = trial.score(ledger / 'stores' / tag, pin['pin'])
    check([report[k] for k in ('fixed', 'failed', 'unresolved', 'rate', 'group_macro_rate')] ==
          [24, 0, 385, None, None], 'controlled reference calibration')
    return dict(fixed=24, failed=0, unresolved=385, suite=suite['suite'])


def scan_matches(text, patterns):
    """Prefix-indexed normalized fragment search without crossing file boundaries."""
    if not patterns:
        return set()
    prefix = collections.defaultdict(list)
    for p in patterns:
        prefix[p[:6]].append(p)
    hits = set()
    for n in range(max(len(text) - 5, 0)):
        possible = prefix.get(text[n:n + 6])
        if possible:
            for p in possible:
                if text.startswith(p, n):
                    hits.add(p)
    return hits


def isolation_scan(vault, legacy, replacements=None):
    """Limit the claim to the release, the evaluation code, its documentation and the actual export."""
    vault = Path(vault)
    check(legacy is not None, 'legacy suite required to scan')
    q, tasks, _, _ = release.base_data()
    bodies = {name: read(p) for name, p in public_paths().items() if p != ROOT / 'isolation.json'}
    for name, raw in (replacements or {}).items():
        bodies[(ROOT / name).relative_to(common.ROOT).as_posix()] = raw
    files, inputs = build.method_files(release.visible_tasks(
        common.parse(replacements['interfaces.json']) if replacements else None))
    check(len(files) == 841 and len(inputs) == 409, 'incomplete export')
    bodies.update({'export/' + n: raw for n, raw in files.items()})
    upstream = {i: ''.join(read(common.ROOT / t['source']).decode().split()) for i, t in tasks.items()}
    # Every exclusion must match the frozen, comment-stripped file byte for byte at its own path.
    visible_originals = set()
    for row in inputs:
        i, name = row['id'], row['entry']
        check(name == i + '/' + q[i]['entry_path'] and sha(files[name]) == tasks[i]['input_sha256'],
              'unverified input projection ' + i)
        visible_originals.add('export/' + name)
    normalized = {name: ''.join(raw.decode().split()) for name, raw in bodies.items()}
    untrusted = {sha(raw) for raw in bodies.values()}
    fragments, values, hashes = set(), set(), set()
    inherited = count = 0
    for i in q:
        folder = Path(vault) / 'formal-409/cases' / i
        contract = load(folder / 'contract.json')
        old_files = sorted((Path(legacy) / 'cases' / q[i]['case_id']).glob('*.rs'))
        inherited += len(old_files)
        paths = list(folder.rglob('*.rs')) + list((vault / 'formal-409/extensions' / i).rglob('*.rs')) + old_files
        for p in paths:
            raw = read(p)
            count += 1
            hashes.add(sha(raw))
            for piece in build.fragments_of(raw.decode()):
                if piece not in upstream[i]:
                    fragments.add(piece)
        extra = vault / 'formal-409/extensions' / i
        if extra.exists():
            rule = read(extra / 'rule.py')
            hashes.add(sha(rule))
            fragments.update(''.join(line.split()) for line in rule.decode().splitlines()
                             if len(''.join(line.split())) >= 42 and not line.strip().startswith('#'))
            spec = load(extra / 'spec.json')
            for probe in [spec['entry'], *spec['behavior']]:
                for item in probe['points']:
                    for name in ['expected', 'wrong']:
                        encoded = common.canonical(item[name]).decode()
                        if len(encoded) >= 12:
                            values.add(encoded)
        for observation in contract['keep']['observations']:
            for key in ('expected', 'wrong'):
                v = ''.join(str(observation[key]).split())
                if len(v) >= 4 and v not in upstream[i]:
                    values.add('"' + v + '"')
                    if len(v) >= 8:
                        values.add(v)
    check(inherited == 818, 'incomplete legacy scan')
    # The raw upstream projection is already public. Record such overlaps, never reclassify private additions as upstream.
    text = '\0'.join(normalized.values())
    patterns = values | fragments
    found = scan_matches(text, patterns)
    hits = {p for p in found if any(p in body for name, body in normalized.items() if name not in visible_originals)}
    paths = sum(bool(PRIVATE_PATH.search(raw)) for raw in bodies.values())
    exact = len(hashes & untrusted)
    if hits or paths or exact:
        raise ValueError('isolation review needed (fragments=%d, paths=%d, full files=%d)' % (len(hits), paths, exact))
    return dict(passed=True, unresolved_hits=0, published=len(bodies) - len(files), exported=len(files),
                code=sum(n.endswith('.py') for n in bodies), visible_requirements=len(inputs), legacy_files=inherited,
                private_rust_files=count, private_fragments=len(fragments), value_patterns=len(values),
                upstream_only=len(found - hits), exact_file_matches=exact, scan_inputs=mark({k: sha(v) for k, v in bodies.items()}))


def publish(vault, legacy):
    """Materialize only reconstructed whitelisted data. Do not republish the previous protocol."""
    projection = Path(vault) / 'formal-409/projection'
    data = projected(projection)
    check(tool_hash(vault) == load(projection / 'versions.json')['controlled'], 'stale tool projection')
    scan = isolation_scan(vault, legacy, data)
    for name, raw in data.items():
        (ROOT / name).write_bytes(raw)
    (ROOT / 'isolation.json').write_bytes(packed(scan))
    (ROOT / 'SHA256SUMS').write_bytes(digests())
    return dict(public=public(), isolation=scan)


def run(controlled_root=None, deep=False, legacy=None):
    report = dict(public=public())
    if controlled_root is not None:
        report['controlled'] = controlled(controlled_root, legacy, deep)
    if deep:
        proc = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'test_scoring.py')], capture_output=True, text=True)
        check(proc.returncode == 0, 'scoring regression failed: ' + proc.stderr[-2000:])
        report['regression'] = [line for line in proc.stderr.splitlines() if line.strip()][-2:]
    return report
