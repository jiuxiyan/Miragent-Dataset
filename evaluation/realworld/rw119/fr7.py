"""Pinned, read-only fr-7 registries. Only the evaluator sees the check metadata."""
import re
from copy import deepcopy
from functools import lru_cache
from pathlib import PurePosixPath

from . import fr_core as fr, edit_core
from .common import BEHAVIOR, EVIDENCE, SCORING, check, index, mark, parse, read, sha
from .projection import project

VERSION = 'fr-7'
PIN = 'c65411c18cc1244f0e1f1579956f54ea934a421b0d13b116e96801d185624ff0'
FILES = {
    SCORING / 'suite.json': 'ce69f3bc582bb67214561a2c143594fdc28e48406f270e6a90eb033c8c18d783',
    SCORING / 'masks.jsonl': 'de117de183570765af213b1c5f0f9dfcff613b9acce910c2e1fa7a2ec02d2b2a',
    SCORING / 'target_controls.jsonl': '43ac3a1f4d651c8d485ed45c42d91cfc8f58d740eff97600d43611fb50a24910',
    BEHAVIOR / 'heldout.jsonl': '5e413c930a2c1b886a53457eabc375fd526406818360d848bb3c2bf1039bd677',
    EVIDENCE / 'targets.jsonl': 'd78016767613ee6b6316e57fd7dbbdb7f8d2694389a1c23d3a63b07bab5e03ee',
}


@lru_cache(maxsize=None)
def registry(path, key='a_id'):
    raw = read(path)
    check(sha(raw) == FILES[path], 'registry drift ' + path.name)
    if path.suffix == '.jsonl':
        return index([parse(x) for x in raw.splitlines()], key)
    doc = parse(raw)
    check(doc['schema'] == fr.SCHEMA and doc['suite'] == PIN, 'fr-7 stamp')
    return index(doc['tasks'])


def tasks():
    return deepcopy(list(registry(SCORING / 'suite.json').values()))


def known(t):
    return registry(SCORING / 'suite.json').get(t['a_id']) == t


def masks(i):
    return registry(SCORING / 'masks.jsonl')[i]


def resolve_submission(t, run, histories):
    check(known(t), 'foreign fr-7 contract')
    i = t['a_id']
    boundary, visible, tree, raw = project(masks(i))
    check(mark(boundary) == t['input'] and mark(tree) == t['old'], 'method projection ' + i)

    def bind(case, files, record):
        label = record['source_file']
        matches = [path for path in visible if files[path]['editable'] and
                   visible[path] == record['original_code'].encode() and
                   (label in ('', '<inline>', path, PurePosixPath(path).name) or label.endswith('/' + path))]
        check(case == i and len(matches) == 1, 'ambiguous or altered source ' + i)
        return matches[0]

    return edit_core.resolve(t, run, histories, boundary['files'], bind, lambda *_: (tree, raw))


def target(i, q):
    b = q['binding']
    v = registry(EVIDENCE / 'targets.jsonl', 'binding')[b]
    check(v['a_id'] == i and v['slot'] == q['slot'], 'wrong target')
    attrs = {k: v[k] for k in ('client', 'selector', 'profile', 'lock', 'environment')}
    if i.startswith('L-'):
        proof = registry(SCORING / 'target_controls.jsonl', 'binding')[b]
        check(proof['a_id'] == i, 'wrong control')
        attrs.update({k: proof[k] for k in ('recipe', 'count', 'inventory')})
    return attrs


def parts(i, binding):
    row = registry(BEHAVIOR / 'heldout.jsonl')[i]
    check(row['binding'] == binding, 'wrong heldout')
    return row['parts']


def checks(t):
    check(known(t), 'not enrolled in fr-7')
    out = []
    for q in t['requirements']:
        if q['kind'] == 'target':
            attrs = target(t['a_id'], q)
        else:
            components = parts(t['a_id'], q['binding'])
            attrs = {'parts': [dict(client=p['client'], profile=p['profile'], lock=p['lock'],
                                    environment=p['environment'], recipe=p.get('configuration'),
                                    selector=mark(p) if p['mode'] != 'exact_stdout' else q['binding'],
                                    mode=p['mode'], exclude=p.get('exclude')) for p in components]}
        out.append(dict(**q, **attrs))
    return out


def compare(meta, attrs, keys):
    check(all(attrs[k] is None or meta[k] == attrs[k] for k in keys), 'check context mismatch')


def semantic_result(t, row, measure):
    """A single semantic slot is a conjunction. A missing sub-result cannot become a pass."""
    doc = row['measurement']
    fr.fields(doc, 'state parts')
    required = parts(t['a_id'], row['binding'])
    check(doc['state'] == 'all_of' and type(doc['parts']) is list and len(doc['parts']) == len(required),
          'incomplete ordinary evidence')
    results = [measure(t, dict(row, measurement=m), p) for p, m in zip(required, doc['parts'])]
    if any(x in fr.UNRESOLVED for x in results):
        return 'invalid_measurement'
    return next((x for x in results if x != 'pass'), 'pass')


def observed(t, row, meta, stdout, part):
    i = t['a_id']
    legacy = i.startswith('L-')
    keys = ['environment', 'lock', 'client', 'profile']
    if row['slot'] != 'heldout':
        attrs = target(i, row)
        compare(meta, attrs, keys + ['selector'] + (['recipe'] if legacy else []))
        if legacy and meta['code'] == 0:
            names = test_inventory(stdout)
            return names is not None and len(names) == attrs['count'] and mark(names) == attrs['inventory']
        return True
    if not legacy:
        p, = parts(i, row['binding'])
        compare(meta, p, keys)
        check(meta['selector'] == row['binding'], 'unexpected semantic selector')
        return sha(stdout) == p['expected']
    check(part and meta['selector'] == mark(part) and meta['recipe'] == part['configuration'],
          'unexpected semantic component')
    compare(meta, part, keys)
    names = test_inventory(stdout)
    if not names:
        return False
    if part['mode'] == 'suite_subset' and part['exclude'] in names:
        names.remove(part['exclude'])
    return len(names) == part['count'] and mark(names) == part['expected']


def old_runner(t, meta, stderr):
    # These two pinned interpreter builds log the command as "Running" without the modern Miri banner.
    return (t['a_id'] in ('L-023', 'L-024') and meta['profile'].endswith('@n2020-12') and
            bool(re.search(rb'(?im)^\s*Running\s+', stderr)))


def test_inventory(stdout):
    """Account for libtest --nocapture, which can put output between the test name and 'ok'."""
    counts = re.findall(rb'(?m)^test result: ok\. ([0-9]+) passed; 0 failed;', stdout)
    names = re.findall(rb'(?m)^test (.+?) \.\.\. ', stdout)
    if not counts or not names or sum(map(int, counts)) != len(names):
        return None
    return sorted(sha(n) for n in names)
