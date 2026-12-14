#!/usr/bin/env python3
"""Rebuild source isolation groups independently from frozen, static A120 artifacts."""
import argparse
import csv
import hashlib
import io
import itertools
import json
import re
import tarfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
try:
    import tomllib
except ImportError:
    import tomli as tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PACKAGE = ROOT / 'Miragent-A120'
EVAL = ROOT / 'evaluation'
EXEC = EVAL / 'execution'
P4 = EXEC / 'p4'
IDS = {f'A-{i:03}' for i in range(1, 121)}
LABELS = {
    'A-009': '相同发行对、不同缺陷族，修复提交不重合。保留两条，核对同一发行版本内的修复边界。',
    'A-010': '跨两个 crate 和三个版本对，A-010 未登记修复提交。按同仓隔离，保留三个候选。',
    'A-015': '相同发行对，两条修复提交不同。分别核对初始化行为与析构行为。',
    'A-025': '同 crate 的不同版本段，均未登记修复提交。保留两条，分别复核合法行为和参考端结果。',
    'A-039': '共享旧版、参考端、公告和修复提交。三条均缺入口，不能决定一题多场景或多个独立修复。',
    'A-061': '跨两个 crate。A-078 为编译轨，其余两条为运行轨。保持轨道分开，同组隔离。',
    'A-063': '同 crate 的不同版本段，A-063 无已登记修复提交。分别复核两个修复目标。',
    'A-067': '两份旧发行包均指向同一仓库。crate、版本、缺陷族均不同，仅扩展隔离范围。',
}


def ensure(valid, message):
    if not valid:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    ensure(sha(data) == expected, 'snapshot changed: ' + path.name)
    return data.decode('utf-8-sig')


def keyed(rows, key='a_id'):
    rows = list(rows)
    result = {r[key]: r for r in rows}
    ensure(len(result) == len(rows), 'duplicate identity ' + key)
    return result


def table(path, digest, key='a_id'):
    return keyed(csv.DictReader(io.StringIO(pinned(path, digest), newline='')), key)


def csv_bytes(rows):
    out = io.StringIO(newline='')
    w = csv.DictWriter(out, list(rows[0]), lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode('utf-8-sig')


def repository(value):
    """Only accept explicitly supported repository hosts and concrete owner/project pairs."""
    if not isinstance(value, str):
        return ''
    u = urlsplit(value.strip())
    if u.scheme not in ('http', 'https') or u.hostname not in ('github.com', 'gitee.com', 'codeberg.org'):
        return ''
    if u.username or u.password or u.port:
        return ''
    parts = u.path.strip('/').split('/')
    if len(parts) < 2 or (len(parts) > 2 and parts[2] not in {'tree', 'blob', 'commit', 'pull', 'issues', 'releases'}):
        return ''
    owner, project = parts[:2]
    project = project.removesuffix('.git')
    if not all(re.fullmatch(r'[\w.-]+', x) and x not in ('.', '..') for x in (owner, project)):
        return ''
    if u.hostname == 'github.com':
        owner, project = owner.lower(), project.lower()
        if owner in {'advisories', 'rustsec'}:
            return ''
    return '/'.join((u.hostname, owner, project))


def catalog_metadata(lines, c):
    n = c['catalog_line'] - 1
    text = [s.replace('\\', '') for s in lines[n:n + 34]]
    ensure(text[0].startswith('### ' + c['a_id'] + ' '), 'catalog location')
    fields = {s.split('**')[1]: s.split('**')[2] for s in text if s.startswith('**')}
    ensure(c['case_id'] in fields['身份'], 'catalog identity')
    source = fields['来源线索']
    refs = set(re.findall(r'(?:RUSTSEC-\d{4}-\d{4}|GHSA-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}|CVE-\d{4}-\d{4,})',
                          source.upper()))
    paths = {repository(x) for x in re.findall(r'https?://[^\s)\]；]+', source + ' ' + fields['修复定位'])} - {''}
    # Equality only. Do not publish root-cause text, command lines or diagnostic details.
    root = re.sub(r'\s+', '', unicodedata.normalize('NFKC', fields['根因链与修复'])).strip(':').casefold()
    return refs, paths, sha(root.encode()) if root and '未记录' != root else ''


def release(c, sums):
    """Validate the original release before reading only package-level provenance metadata."""
    name = c['crate'] + '-' + c['version']
    rel = 'cases/' + c['a_id'] + '/source/' + name
    ensure(re.fullmatch(r'[a-zA-Z0-9_.+-]+', name) and rel == c['source_tree']
           and rel + '.crate' == c['source_archive'], 'release identity')
    raw = (PACKAGE / (rel + '.crate')).read_bytes()
    ensure(sha(raw) == c['source_sha256'] == sums[rel + '.crate'], 'old release bytes')
    metadata = {}
    with tarfile.open(mode='r:gz', fileobj=io.BytesIO(raw)) as tar:
        for member in tar:
            filename = member.name.removeprefix(name + '/')
            if filename not in ('Cargo.toml', 'Cargo.toml.orig', '.cargo_vcs_info.json'):
                continue
            ensure(member.isfile() and member.name == name + '/' + filename and
                   filename not in metadata and member.size < 2**20, 'archive metadata layout')
            data = tar.extractfile(member).read()
            key = rel + '/' + filename
            ensure(data == (PACKAGE / key).read_bytes() and sha(data) == sums[key], 'release metadata bytes')
            metadata[filename] = data
    pkg = tomllib.loads(metadata['Cargo.toml'].decode())['package']
    ensure((pkg['name'], pkg['version']) == (c['crate'], c['version']), 'Cargo identity')
    pub = repository(pkg.get('repository'))
    original = metadata.get('Cargo.toml.orig')
    orig = repository(tomllib.loads(original.decode()).get('package', {}).get('repository')) if original else ''
    ensure(not orig or orig == pub, 'conflicting package repository')
    vcs = metadata.get('.cargo_vcs_info.json')
    commit = json.loads(vcs)['git']['sha1'] if vcs else ''
    ensure(not commit or re.fullmatch('[0-9a-f]{40}', commit), 'VCS identity')
    return pub, orig, commit, sha(metadata['Cargo.toml']), set(metadata)


def components(nodes, edges):
    # Undirected graph traversal after pairwise comparison. No input split identifiers are used.
    neighbors = defaultdict(set)
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)
    unseen = set(nodes)
    mapping = {}
    while unseen:
        first = min(unseen)
        frontier = [first]
        while frontier:
            current = frontier.pop()
            if current not in unseen:
                continue
            unseen.remove(current)
            mapping[current] = first
            frontier.extend(neighbors[current] & unseen)
    return mapping


def aggregate(mapping):
    out = defaultdict(list)
    for a in sorted(mapping):
        out[mapping[a]].append(a)
    return out


def links(x, y):
    shared_fixes = x['fixes'] & y['fixes']
    old = x['old'] == y['old']
    ref = x['ref'] == y['ref']
    same_crate = x['crate'] == y['crate']
    same_catalog = bool(x['catalog'] and x['catalog'] == y['catalog'])
    same_pub = bool(x['published'] and x['published'] == y['published'])
    same_vcs = bool(x['vcs'] and x['vcs'] == y['vcs'])
    overlap = bool({x['old'], x['ref']} & {y['old'], y['ref']})
    metadata_repos = bool(({x['catalog'], x['published']} & {y['catalog'], y['published']}) - {''})
    shared_notices = x['advisories'] & y['advisories']
    root = bool(x['root'] and x['root'] == y['root'])
    original = bool(same_crate or same_catalog or old or shared_fixes)
    # A strong static provenance link is sufficient for *isolation*, never for a scored-task merge.
    isolation = original or metadata_repos or same_vcs or overlap
    signals = {
        'same_crate': int(same_crate), 'same_catalog_repo': int(same_catalog),
        'same_package_repo': int(same_pub), 'repo_either_source': int(metadata_repos),
        'same_vcs': int(same_vcs), 'same_old': int(old), 'same_reference': int(ref),
        'release_overlap': int(overlap), 'shared_fix_commits': len(shared_fixes),
        'shared_advisories': len(shared_notices), 'identical_root_text': int(root),
        'same_family': int(x['family'] == y['family']), 'same_track': int(x['track'] == y['track']),
        'same_batch': int(x['batch'] == y['batch']),
        'both_fix_lists_present': int(bool(x['fixes'] and y['fixes'])),
        'linked_in_p4_rebuild': int(original), 'isolation_link': int(isolation),
    }
    return original, isolation, signals


def build():
    cases = keyed(map(json.loads, pinned(EVAL / 'data/cases.jsonl',
                      'c04e6a48a3be5201ea14c9cd7b624f58981a687d3d9ea9036faa81f1c1412ef1').splitlines()))
    endpoints = table(EVAL / 'data/endpoints.csv', '3a176ec829a8d0058382536123f491536f3ce87cc88691cbad47545b685ede33')
    old_groups = table(P4 / 'groups.csv', '98eaab6079bce400531f053a51594212295d8dbc0f92ec7cfea60d0f05f4ddea', 'split_group')
    p4 = table(P4 / 'dispositions.csv', '4538e4ed29beeb4463831c75a17b25997e70105dc3be4e5d03f5fce7d377ae94')
    lines = pinned(ROOT / 'Miragent A级数据集全量目录（120条）.md',
                   '3904876690a8d766fcf70459e92ce7ea50c39d53744081e897ca1f3c1996fbb9').splitlines()
    sums = {p: h for h, p in (r.split('  ', 1) for r in pinned(PACKAGE / 'SHA256SUMS',
            'a5188dba1b27c06817f5271f63263ba5db6187476fc773579e1e3f0afe219c4e').splitlines())}
    calibration = json.loads(pinned(EXEC / 'p2/binding.json',
        'f7c3a8dce37e0d3792fd22cf083f37f54860f89e88dbd05faa774201d883c56c'))
    ensure(calibration['scope'] == 'synthetic_binding_on_legal_controls_only', 'calibration purpose')
    dev = Counter((r['a_id'], r['mode']) for r in calibration['observations'])
    calibrated = {a for a, mode in dev}
    ensure(calibrated == {'A-062', 'A-074'} and dev == Counter(itertools.product(
        calibrated, ['unchanged', 'expected', 'deviation'])), 'calibration record')
    ensure(set(cases) == set(endpoints) == set(p4) == IDS, 'incomplete ledger')
    data = {}
    totals = Counter()
    for a in sorted(IDS):
        c, ep = cases[a], endpoints[a]
        ensure(all(c[k] == ep[k] for k in ('case_id', 'crate', 'version', 'reference_endpoint', 'source_sha256'))
               and (c['fixed_version'] or '') == ep['fixed_version']
               and c['track'] == p4[a]['track'] and p4[a]['decision'] == '暂缓', 'static snapshot mismatch')
        notices, paths, root = catalog_metadata(lines, c)
        pub, orig, vcs, manifest, files = release(c, sums)
        totals.update(files)
        cat = repository(c['repository'])
        ensure(not c['repository'] or cat, 'unsupported catalog repository')
        fixes = set(c['fix_commits'])
        ensure(all(re.fullmatch('[0-9a-f]{40}', k) for k in fixes), 'malformed fix metadata')
        status = ('match' if pub and pub == cat else 'different' if pub and cat else
                  'catalog_only' if cat else 'package_only' if pub else 'neither')
        data[a] = dict(crate=c['crate'], family=c['family'], track=c['track'], batch=p4[a]['batch'],
                       old=ep['source_sha256'], ref=ep['reference_sha256'], catalog=cat,
                       published=pub, original=orig, vcs=vcs, manifest=manifest, repo_status=status,
                       advisories=notices, paths=paths, root=root, fixes=fixes)

    edges = {pair: links(*(data[i] for i in pair)) for pair in itertools.combinations(sorted(IDS), 2)}
    split = components(IDS, [pair for pair, fields in edges.items() if fields[0]])
    isolation = components(IDS, [pair for pair, fields in edges.items() if fields[1]])
    prior, groups = aggregate(split), aggregate(isolation)
    ensure(set(prior) == set(old_groups) and all(old_groups[k]['members'].split() == v
           for k, v in prior.items()), 'independent P4 partition mismatch')
    ensure(all(split[a] == p4[a]['split_group'] == cases[a]['split_group'] for a in IDS), 'P4 labels')
    ensure(set(LABELS) == {k for k, v in groups.items() if len(v) > 1}, 'new group requires review')
    ensure(all(len({isolation[a] for a in v}) == 1 for v in prior.values()), 'split historical group')
    assignments, review, pairs = [], [], []
    for a in sorted(IDS):
        g, d = isolation[a], data[a]
        assignments.append(dict(a_id=a, split_group=split[a], isolation_group=g, track=d['track'],
            batch=d['batch'], crate=d['crate'], source_batch=cases[a]['snapshot_batch'],
            source_repository_check=d['repo_status'], catalog_link_supports_package=int(bool(d['published'] and d['published'] in d['paths'])),
            original_manifest_confirms_repo=int(bool(d['original'])), package_manifest_sha256=d['manifest'],
            release_vcs_available=int(bool(d['vcs'])), fix_commit_count=len(d['fixes']),
            advisory_count=len(d['advisories']), endpoint_only=int(not cases[a]['fixed_version']),
            evaluator_calibration=int(a in calibrated), method_tuning='unknown',
            boundary='joint_review' if len(groups[g]) > 1 else 'single_candidate',
            task_merge='not_approved', decision='暂缓'))
    for g, members in sorted(groups.items()):
        batch = sorted({data[a]['batch'] for a in members})
        track = sorted({data[a]['track'] for a in members})
        review.append(dict(isolation_group=g, members=' '.join(members), member_count=len(members),
             prior_groups=' '.join(sorted({split[a] for a in members})), batches=' '.join(batch), tracks=' '.join(track),
             cross_batch=int(len(batch)>1), cross_track=int(len(track)>1), evaluator_calibration=int(bool(set(members) & calibrated)),
             review_note=LABELS.get(g, '当前无跨编号同源证据，保留候选，必过场景待核实。'),
             scored_tasks=0, task_merge='not_approved', decision='暂缓'))
        for a, b in itertools.combinations(members, 2):
            pairs.append(dict(isolation_group=g, left=a, right=b, **edges[a,b][2]))
    issues = [(a,b) for (a,b),(_,_,x) in edges.items() if isolation[a] != isolation[b] and
              (x['shared_advisories'] or x['identical_root_text'] or data[a]['paths'] & data[b]['paths'])]
    ensure(not issues, 'unresolved cross-group advisory, root text or repository link')
    summary = dict(candidate_ids=len(data), tracks=Counter(t['track'] for t in data.values()), p4_groups=len(prior),
       isolation_groups=len(groups), pairwise_comparisons=len(edges), within_group_pairs=len(pairs),
       historical_label_changes=[a for a in sorted(IDS) if split[a] != isolation[a]],
       additional_edges=[list(k) for k,(before, after, _) in edges.items() if after and not before],
       group_sizes=Counter(len(v) for v in groups.values()), multi_id_candidates=sum(len(v) for v in groups.values() if len(v)>1),
       cross_batch_groups=sum(r['cross_batch'] for r in review), cross_track_groups=sum(r['cross_track'] for r in review),
       old_archive_rows=len(data), distinct_old_archives=len({x['old'] for x in data.values()}),
       verified_manifest_rows=totals, repository_comparison=Counter(x['repo_status'] for x in data.values()),
       cases_with_advisory=sum(bool(d['advisories']) for d in data.values()),
       cases_with_fix_commit=sum(bool(d['fixes']) for d in data.values()),
       pairs_sharing_fix_commit=sum(bool(r['shared_fix_commits']) for r in pairs),
       pairs_sharing_advisory=sum(bool(r['shared_advisories']) for r in pairs),
       pairs_sharing_root_text=sum(r['identical_root_text'] for r in pairs),
       evaluator_calibration=sorted(calibrated), repair_method_tuning='unknown', scored_tasks=0,
       approved_task_merges=0, independent_task_count=None, manual_signoff=False)
    return {'assignments.csv': csv_bytes(assignments), 'pairs.csv': csv_bytes(pairs),
            'groups.csv': csv_bytes(review), 'summary.json': (json.dumps(summary, indent=2, sort_keys=True) + '\n').encode()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    files = build()
    for name, body in files.items():
        target = HERE / name
        ensure(not target.is_symlink(), 'output symlink')
        if args.write:
            target.write_bytes(body)
        else:
            ensure(target.read_bytes() == body, name + ' mismatch')
    print('Verified static release metadata, group boundaries and outputs.')
