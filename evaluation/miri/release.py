"""Validate the admitted cases, service contracts and the independently versioned reporting suite."""
import collections
import hashlib
from pathlib import Path

import scoring
from common import (DATA, HERE, INPUTS, LICENSES, ROOT, SUPPORT, UPSTREAM_COMMIT, check,
                    csvbytes, digest, index, jsonlines, load, mark, masked, packed, read, records, sha, table)

CODE = ['common.py', 'dataset.py', 'release.py', 'scoring.py']
INPUT_PIN = '14ae215a5554e467c3fe7d6315de587e0adcccd09110c04f245b8697b87faed1'
SERVICE = '59465fd9492f82f08880ddd09a20c7c6a288de391e960e30638580d1b29c6693'
TOOLS = 'c18b3687d1162d2a6b8ff963e538852bff2f0c7cd7a4d956f1df7021a73157f2'


def tree(root):
    root = Path(root)
    check(root.is_dir() and root.resolve() == root.absolute(), 'missing or redirected directory')
    result = {}
    for p in root.rglob('*'):
        check(not p.is_symlink() and (p.is_dir() or p.is_file()), 'invalid tree member')
        if p.is_file():
            result[p.relative_to(root).as_posix()] = sha(read(p))
    return result


def checksums():
    files = {}
    for folder in (HERE, DATA):
        for p in folder.rglob('*'):
            if p == HERE / 'SHA256SUMS' or '__pycache__' in p.parts:
                continue
            check(not p.is_symlink(), 'unexpected symlink')
            if p.is_file():
                files[p.relative_to(ROOT).as_posix()] = sha(read(p))
    return ''.join(f'{files[k]}  {k}\n' for k in sorted(files)).encode()


def method_files(selected=None):
    rows = records(INPUTS / 'inputs.jsonl')
    if selected is not None:
        check(selected and selected <= set(index(rows)), 'unknown or empty selection')
        rows = [r for r in rows if r['id'] in selected]
    paths = list(LICENSES)
    for r in rows:
        paths.extend([r['entry'], r['id'] + '/REQUIREMENTS.md'])
        if r['editable'] != ['src/main.rs']:
            paths.extend(r['id'] + '/utils/' + f for f in SUPPORT)
    return {**{name: read(INPUTS / name) for name in paths}, 'inputs.jsonl': jsonlines(rows)}


def check_inputs(tasks):
    rows = records(INPUTS / 'inputs.jsonl')
    check(sha(jsonlines(rows)) == INPUT_PIN and list(index(rows)) == list(tasks), 'input inventory')
    files = method_files()
    check(len(files) == 837 and tree(INPUTS) == {k: sha(v) for k, v in files.items()}, 'input file set')
    for name, pin in LICENSES.items():
        raw = files[name]
        check(hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest() == pin, 'upstream license')
    for r in rows:
        i = r['id']
        t = tasks[i]
        entry, = t['editable']
        check(r['editable'] == [entry] and r['entry'] == i + '/' + entry and r['edition'] == '2021', 'entry ' + i)
        body = files[i + '/REQUIREMENTS.md']
        check(r['sha256'] == sha(files[r['entry']]) == t['input'] and
              r['constraints'] == sha(body) == t['constraints'], 'input or constraint ' + i)
        support = {k: sha(files[i + '/' + k]) for k in t['support']}
        check(support == t['support'] and
              mark({entry: t['input'], 'REQUIREMENTS.md': sha(body), **support}) == t['input_tree'], 'tree ' + i)
        check(t['selection_group'] == mark([t['group'], t['input'], sha(body.split(b'\n', 1)[1]), support]),
              'selection identity ' + i)


def check_upstream(tasks, held):
    directory = DATA / 'upstream'
    wanted = {key: sha(read(INPUTS / key)) for key in LICENSES}
    catalog = index(table(DATA / 'index.csv'))
    check(catalog.keys() == tasks.keys(), 'index roster')
    configs = records(DATA / 'configurations.jsonl')
    ui = index(configs, 'slot')
    check(len(ui) == 455, 'UI count')
    seen = set()
    for i, task in tasks.items():
        t = catalog[i]
        h = held[i]
        targets = [p for p in h['plans'] if p['kind'] == 'target']
        check(t['input_group'] == task['group'] and t['evidence_class'] == h['evidence_class']
              and t['entry'] == i + '/' + task['editable'][0] and len(targets) == int(t['ui_count'])
              and t['ui_slots'].split('|') == [p['slot'] for p in targets], 'incorrect index ' + i)
        path = Path(t['source'])
        check(path.parts[:2] == ('tests', 'fail') and '..' not in path.parts and path.suffix == '.rs', 'source path')
        src = read(directory / path)
        check(sha(masked(src.decode()).encode()) == task['input'], 'original and method input differ ' + i)
        wanted[path.as_posix()] = sha(src)
        for name, value in task['support'].items():
            wanted['tests/' + name] = value
        for p in targets:
            slot = p['slot']
            u = ui[slot]
            check(slot not in seen and u['id'] == i and u['source_sha256'] == sha(src)
                  and u['input_sha256'] == task['input'], 'source binding ' + slot)
            seen.add(slot)
            check(p['revision'] == u['revision'] and p['flags'] == u['flags'] and p['target'] == u['target'] == t['target']
                  and p['argv'] == u['arguments_sha256'] == sha(packed(u['arguments'])), 'configuration ' + slot)
            check(u['stderr'] not in wanted and u['stderr'].endswith('.stderr'), 'diagnostic path')
            wanted[u['stderr']] = u['expected_sha256']
    check(seen == ui.keys() and len(wanted) == 869 and tree(directory) == wanted, 'upstream inventory or bytes')


def derive():
    service = load(HERE / 'measurement.json')
    versions = service['versions']
    check(service['suite'] == SERVICE and service['tools'] == mark(versions) == TOOLS, 'measurement version')
    check(versions['environment'] == sha(read(HERE / 'environment.json')) and
          load(HERE / 'environment.json')['upstream'] == UPSTREAM_COMMIT, 'environment')
    tasks = index(records(HERE / 'tasks.jsonl'))
    admissions = load(HERE / 'admission.json')
    held = index(records(HERE / 'heldout.jsonl'))
    cov = index(table(HERE / 'coverage.csv'))
    check(len(tasks) == 407 and list(tasks) == sorted(tasks) == list(held) == list(cov) == sorted(admissions),
          'admitted roster')
    reqs, groups, kinds = [], collections.defaultdict(list), collections.Counter()
    for i, t in tasks.items():
        h, a, c = held[i], admissions[i], cov[i]
        scoring.validate_plan(t, h)
        check(t['admission'] == mark(a) and a['contract'] == t['contract'] and digest(a['evidence'])
              and a['version'] == mark([versions, dict(t, admission=None), h['binding']]), 'admission ' + i)
        plans = h['plans']
        ui = [p for p in plans if p['kind'] == 'target']
        entries = [p for p in plans if p['kind'] == 'entry']
        keep = [p for p in plans if p['kind'] == 'keep']
        behavior = [p for p in plans if p['kind'] == 'behavior']
        check([(p['target'], p['revision'], p['flags']) for p in ui] ==
              [(p['target'], p['revision'], p['flags']) for p in entries], 'entry coverage ' + i)
        check(behavior and keep and len(behavior) % len(keep) == 0 and
              [p['flags'] for p in behavior] == [p['flags'] for p in keep] * int(c['behavior_probes'])
              and all(p['runner'] == 'instrumented' for p in entries + behavior), 'behavior coverage ' + i)
        check(c['proof'] == a['evidence'] and c['evidence_class'] == h['evidence_class'] and
              int(c['ui']) == int(c['entry_ui']) == len(ui) and c['drift_confirmed'] == '1' and
              int(c['r1']) == int(c['sealed']) >= int(c['rebuild']) > 0 and int(c['all_mutations']) > 0
              and (int(c['defined_clients']) > 0) == (h['evidence_class'] == 'dual'), 'coverage ' + i)
        groups[t['group']].append(i)
        kinds[h['evidence_class']] += 1
        for r in t['requirements']:
            reqs.append(dict(id=i, group=t['group'], editable=t['editable'][0],
                             target=ui[0]['target'], contract=t['contract'], **r))
    check(len(groups) == 406 and [g for g in groups.values() if len(g) > 1] == [['M-274', 'M-361']]
          and len({t['selection_group'] for t in tasks.values()}) == 406, 'shared input group')
    check(kinds == {'dual': 82, 'specified': 325} and len(reqs) == 862
          and csvbytes(reqs, 'id group editable target contract kind slot binding'.split())
          == read(HERE / 'requirements.csv'), 'requirement coverage')
    check_inputs(tasks)
    check_upstream(tasks, held)
    suite = dict(schema='miragent-miri-407-suite/1', purpose='formal', inputs=INPUT_PIN, tools=TOOLS,
                 measurement_suite=SERVICE, tasks=list(tasks.values()),
                 implementation={name: sha(read(HERE / name)) for name in CODE})
    suite['suite'] = mark(suite)
    manifest = dict(schema='miragent-miri-407/1', formal=suite['suite'], inputs=INPUT_PIN, tools=TOOLS,
                    tasks=len(tasks), admitted=len(admissions), groups=len(groups), ui=len(reqs)-len(tasks),
                    requirements=len(reqs), evidence=dict(kinds), upstream=UPSTREAM_COMMIT)
    return suite, list(held.values()), manifest


def release():
    suite, held, summary = derive()
    check(load(HERE / 'manifest.json') == summary and read(HERE / 'suite.json') == packed(suite), 'release digest')
    return suite, held
