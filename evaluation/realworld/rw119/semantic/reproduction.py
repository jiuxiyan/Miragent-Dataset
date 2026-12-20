"""Check the clean offline rebuild of all supplemental clients, including both correction arms."""
from collections import Counter
from datetime import datetime

from ..common import check, digest, load, mark, packed, read, sha, verify_files
from .baseline import private
from .release import RELEASE, PIN as SUITE, registry
from .replay import native_files

PIN = '03433858f10630bd0d9bb57272635bad330d9fc6d5f49e97ee0492f4e13d856b'
OFFLINE = '51e1764904ad77e2622df2f12b33534d430918e256956be95c70b28c7c12d8d0'
ARCHIVE = '9d1e7ea4ab32e10e0238c94237813b3bdadef2548e39e4eef5035cde7a0ee69c'


def controlled_inventory(root):
    store = private(root)
    checksums = read(store / 'SHA256SUMS')
    check(sha(checksums) == ARCHIVE, 'controlled inventory seal')
    checked = set()
    for line in checksums.decode().splitlines():
        h, key = line.split('  ', 1)
        path = store / key
        check(key not in checked and store in path.resolve().parents and digest(h) and sha(read(path)) == h,
              'controlled file mismatch')
        checked.add(key)
    check(len(checked) == 10248, 'incomplete controlled archive')
    return len(checked)


def offline_cache(store):
    path = store / 'offline'
    check(sha(read(path / 'hashes.json')) == OFFLINE, 'offline package list')
    hashes = load(path / 'hashes.json')
    check({p.relative_to(path).as_posix(): sha(read(p)) for p in path.rglob('*')
           if p.is_file() and p != path / 'hashes.json'} == hashes, 'offline package inventory')
    all_packages = load(path / 'packages.json')
    present = {p.name: hashes['registry/' + p.name] for p in (path / 'registry').glob('*.crate')}
    check(len(all_packages) == 516 and len(present) == 493 and
          all(all_packages[k] == v for k, v in present.items()), 'cached package hashes')
    vendor = store.parent / 'legacy46/inputs/L-019/client/vendor@n2021-09'
    vendored = {p.relative_to(vendor).as_posix(): sha(read(p)) for p in vendor.rglob('*') if p.is_file()}
    check(vendored, 'missing legacy vendor')
    return dict(offline=OFFLINE, package_inventory=len(all_packages), available=len(present),
                not_in_local_registry=len(all_packages)-len(present), vendor=mark(vendored),
                driver=mark([sha(read(store / k)) for k in ('repeat_native.py', 'internal/normal.py',
                                                            'internal/pairs.py')]))


def stage(root):
    store = private(root)
    details = offline_cache(store)
    output = store / 'reconfirm'
    doc, rules = registry()
    tasks = {t['a_id']: t for t in doc['tasks']}
    runs = Counter()
    evidence = []
    for layer in ('primary', 'focus', 'ownership'):
        for i, h in rules.items():
            for p in h['supplements']:
                if p['layer'] != layer:
                    continue
                for side in ('old', 'reference'):
                    folder, prior, obs, label = native_files(store, i, layer, side)
                    base = load(store / 'receipts' / i / side / 'receipt.json')
                    directory = output / layer / i / side
                    r = load(directory / 'record.json')
                    started = datetime.fromisoformat(r['started'])
                    check((r['layer'], r['a_id'], r['side']) == (layer, i, side)
                          and r['source_tree'] == tasks[i][side] and r['client'] == p['client']
                          and all(r[key] == prior[key] for key in ('profile', 'lock', 'manifest'))
                          and r['enrolled'] == p[side] == sha(packed(prior))
                          and r['build'] == base['build']['arguments'] and r['exit'] == 0
                          and digest(r['compiled']) and datetime.fromisoformat(
                              prior['finish' if layer == 'ownership' else 'finished']) < started
                          < datetime.fromisoformat(r['finished']), 'clean rebuild ' + i)
                    check(all(sha(read(directory / ('build.' + k))) == r['build_' + k] for k in ('stdout', 'stderr'))
                          and len(r['runs']) == len(obs) == 3 + len(p['checks']), 'build evidence ' + i)
                    for j, (expected, measured) in enumerate(zip(obs, r['runs'])):
                        check(measured == {k: expected[k] for k in ('arguments', 'code', 'stdout', 'stderr')},
                              'reproduction status ' + i)
                        for stream in ('stdout', 'stderr'):
                            name = label(j) + '.' + stream
                            data = read(directory / name)
                            check(data == read(folder / name) and sha(data) == measured[stream], 'output drift ' + i)
                        runs['correction' if layer == 'ownership' else
                             ('positive' if j < 3 else 'negative')] += 1
                    evidence.append(r)
    manifest = load(output / 'summary.json')
    check(manifest == dict(suite=SUITE, selected=sorted(rules), offline=OFFLINE, measurements=mark(evidence),
                           builds=254, processes=1124, method_trials=0) and len(evidence) == 254
          and runs == dict(positive=756, negative=360, correction=8)
          and len(list(output.glob('*/*/*/record.json'))) == len(evidence), 'incomplete rerun')
    return dict(details, endpoints=len(evidence), processes=sum(runs.values()), classes=dict(runs),
                results=mark(evidence), different=0, method_trials=0, suite=SUITE)


def verify(root=None):
    result = stage(root) if root else load(RELEASE / 'reproduction.json')
    check(mark(result) == PIN, 'reproduction pin')
    verify_files(RELEASE, {'reproduction.json': packed(result)})
    return result
