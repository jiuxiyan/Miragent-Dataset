"""Resolve only client sources and Cargo inputs enrolled in the two public suites."""
from collections import Counter
from pathlib import Path
import re

from rw119.common import series, check, mark, parse, read, sha
from rw119.semantic.release import registry

HERE = Path(__file__).resolve().parent
CASES = HERE / 'cases'
TREE = '821a595be6a86545aa7a5790953a29cf4b0961e6aab375ed4ccd2ef4882765df'
ENVIRONMENTS = '1fae91cd4df588f9e63f8e36b542283a36f1160ac31dcec6172848fbac9d6cfd'
LEGACY = 'a6982c408db9187c6153e758b73233dedb3cfc16c4ede657dcc0bfeb4847eea1'


def inputs(i, inherited):
    folder = CASES / i
    files = {}
    for name in ('Cargo.lock', 'Cargo.toml'):
        path = folder / 'inherited' / name
        files[name] = read(path if inherited and path.exists() else folder / name)
    return files


def legacy_inputs(i, options, part):
    names = inputs(i, True)
    check(sha(names['Cargo.lock']) == part['lock'], 'wrong legacy lock ' + i)
    cmd = options['command']
    check(mark([options['miriflags'], options['rustflags']]) == part['configuration'],
          'changed interpreter flags ' + i)
    if part['mode'] == 'suite_subset':
        check(i == 'R-105' and cmd == ['test', '--offline', '--locked', '--release', '--lib'],
              'unknown embedded suite')
        return {'subject/Cargo.lock': names['Cargo.lock']}
    name = cmd[cmd.index('--test') + 1]
    check(part['mode'] == 'test_set' and re.fullmatch(r'[a-zA-Z0-9_-]+', name), 'legacy selector')
    source = read(CASES / i / 'inherited' / (name + '.rs'))
    check(sha(source) == part['client'], 'different legacy client ' + i)
    if '@n202' in part['profile']:
        check(b'edition = "2018"' in names['Cargo.toml'], 'legacy manifest edition')
    return {'client/Cargo.lock': names['Cargo.lock'], 'client/Cargo.toml': names['Cargo.toml'],
            'client/tests/' + name + '.rs': source}


def native_inputs(i, part, inherited):
    data = inputs(i, inherited)
    if inherited:
        check(part['mode'] == 'exact_stdout' and series(i) == 'A', 'not an A client')
        path = CASES / i / 'inherited/main.rs'
    else:
        check(sha(data['Cargo.toml']) == part['manifest'], 'changed native manifest ' + i)
        path = CASES / i / (part['layer'] + '.rs')
    data['source'] = read(path)
    check(sha(data['source']) == part['client'] and sha(data['Cargo.lock']) == part['lock'],
          'native client or lock mismatch ' + i)
    return data


def package_set(lock):
    # Frozen v3/v4 Cargo.lock files use one package stanza per pinned version.
    packages = []
    for item in lock.decode().split('[[package]]')[1:]:
        fields = dict(re.findall(r'(?m)^(name|version|checksum) = "([^"]+)"$', item))
        packages.append((fields['name'], fields['version'], fields.get('checksum')))
    check(packages, 'empty dependency set')
    return mark(sorted(packages))


def index():
    plans = read(HERE / 'legacy.json')
    envs = read(HERE / 'environments.json')
    check(sha(plans) == LEGACY and sha(envs) == ENVIRONMENTS, 'changed semantic configuration')
    return parse(plans), parse(envs)


def verify():
    legacy, envs = index()
    for table in envs.values():
        check(all(mark(value) == key for key, value in table.items()), 'changed environment')
    inventory = {}
    for path in CASES.rglob('*'):
        check(not path.is_symlink(), 'unexpected link')
        if not path.is_dir():
            inventory[path.relative_to(CASES).as_posix()] = sha(read(path))
    check(mark(inventory) == TREE, 'changed semantic inputs')
    _, rules = registry()
    check(set(legacy) == {i for i in rules if series(i) == 'L'}, 'wrong legacy roster')
    counts = Counter()
    for i, held in rules.items():
        old = held['inherited']['parts']
        if i in legacy:
            check(len(legacy[i]) == len(old), 'incomplete legacy commands ' + i)
            for options, part in zip(legacy[i], old):
                legacy_inputs(i, options, part)
                counts['legacy'] += 1
        else:
            part, = old
            native_inputs(i, part, True)
            check(part['environment'] in envs['inherited'], 'unknown A environment')
            counts['exact_stdout'] += 1
        for part in held['supplements']:
            data = native_inputs(i, part, False)
            check(part['environment'] in envs['native'] and part['registry'] == package_set(data['Cargo.lock']),
                  'unbound build inputs ' + i)
            counts[part['layer']] += 1
    check(counts == dict(exact_stdout=90, legacy=34, primary=119, focus=7, ownership=1),
          'incomplete semantic roster')
    return dict(tasks=len(rules), subchecks=sum(counts.values()), inherited=124, supplements=127,
                clients=sum(p.endswith('.rs') for p in inventory),
                locks=sum(p.endswith('Cargo.lock') for p in inventory), components=dict(counts))
