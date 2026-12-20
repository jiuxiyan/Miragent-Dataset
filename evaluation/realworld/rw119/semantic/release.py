"""P5.145. Deterministic, opt-in fr-8 catalog. Never replace the frozen fr-7 registries."""
from collections import Counter
from .. import delivery
from ..common import (RW, ROOT, DELIVERY, check, csvbytes, ids, index, jsonlines, load, mark, packed,
                      read, records, sha, table)
from .baseline import BASELINE, FR7, TAG
from .controls import BULK, PILOT
from .boundaries import BOUNDARIES

RELEASE = RW / 'P5.145'
VERSION = 'fr-8'
PIN = '81de5994e9e586550a89778d883847ce0d7978a3497901782c8006d9052313d3'
fr = delivery.score.fr
sc = delivery.score


def supplement(layer, evidence, primary):
    """A measurement uses the original build context even for a correction."""
    correction = layer == 'ownership'
    old, ref = evidence['old'], evidence['reference']
    build = primary['old'] if correction else old
    checks = [evidence['check']] if correction else evidence['client_plan']['checks']
    expected = ref['runs' if correction else 'observations'][0]
    check(expected['code'] == 0 and fr.valid(expected['stdout']) and expected['stderr'] == sc.EMPTY
          and (old['runs'][0]['code'] == 71 if correction else old['observations'][0] == expected)
          and all(old[k] == build[k] for k in ('manifest', 'lock', 'profile')), 'unpaired observation')
    return dict(layer=layer, mode='native_observation', rule='correct' if correction else 'preserve',
                profile='native-dev', client=old['client'], environment=old['profile'], lock=old['lock'],
                manifest=old['manifest'], registry=build['registry'], build=build['build']['arguments'],
                checks=checks, expected=expected['stdout'], old=sha(packed(old)), reference=sha(packed(ref)))


def derive():
    prior = ids(DELIVERY / 'tasks.jsonl')
    original = ids(DELIVERY / 'heldout.jsonl')
    anchors = ids(BASELINE / 'maintenance.jsonl')
    primary = index(records(PILOT / 'controls.jsonl') + records(BULK / 'controls.jsonl'))
    focus = ids(BULK / 'focus.jsonl')
    correction = load(BULK / 'ownership.json')
    check(correction['a_id'] == 'A-089' and set(focus) == set(BOUNDARIES)
          and set(original) == set(primary) == set(prior), 'unexpected cohort')
    cases, tasks, held = [], [], []
    for t in sc.suite('fr-7'):
        i = t['a_id']
        item, base, pair = prior[i], original[i], primary[i]
        check(item['contract'] == t['id'] and base['binding'] == item['heldout']
              and t['input'] == item['input'] and t['old'] == item['original_tree'] == pair['old']['tree']
              and item['verified_tree'] == pair['reference']['tree'] != t['old']
              and (t['reference'] != item['verified_tree']) == (i in anchors), 'wrong contract ' + i)
        supplements = [supplement('primary', pair, pair)]
        if i in focus:
            supplements.append(supplement('focus', focus[i]['evidence'], pair))
        if i == correction['a_id']:
            supplements.append(supplement('ownership', correction, pair))
        conditions = dict(a_id=i, inherited=base, supplements=supplements)
        binding = mark([VERSION, conditions])
        held.append(dict(conditions, binding=binding))
        reqs = fr.validate(t)
        check(reqs['heldout']['binding'] == base['binding'] and
              {q['binding'] for q in reqs.values() if q['kind'] == 'target'} == set(item['bindings']),
              'bad inherited slot ' + i)
        new = {k: v for k, v in t.items() if k != 'id'}
        new['requirements'] = [dict(q, binding=binding) if q['slot'] == 'heldout' else q
                               for q in t['requirements']]
        new['reference'] = item['verified_tree']
        task = fr.seal(new)
        tasks.append(task)
        parts = base['parts'] + supplements
        roles = Counter(p.get('rule', 'preserve') for p in parts)
        cases.append(dict(item, fr7_contract=t['id'], fr7_heldout=base['binding'], fr7_reference=t['reference'],
                          fr7_subchecks=len(base['parts']), contract=task['id'], heldout=binding,
                          subchecks=len(parts), preserve=roles['preserve'], correct=roles['correct'],
                          semantic_decision='retain_and_correct' if roles['correct'] else 'preserve'))
    flat = [p for h in held for p in h['supplements']]
    check(len(cases) == len(index(cases, 'contract')) == len(index(cases, 'heldout')) == 119
          and len({t['group'] for t in tasks}) == 111
          and len({q['binding'] for t in tasks for q in t['requirements']}) == 575
          and sum(r['goals'] for r in cases) == 172 and sum(r['configurations'] for r in cases) == 456
          and sum(r['fr7_subchecks'] for r in cases) == 124
          and sum(r['preserve'] for r in cases) == 248 and sum(r['correct'] for r in cases) == 3
          and all(r['preserve'] > 0 and r['preserve'] + r['correct'] == r['subchecks'] for r in cases)
          and len(index(flat, 'client')) == 127
          and Counter(p['rule'] for p in flat) == dict(preserve=126, correct=1)
          and not {p['client'] for p in flat}.intersection(q['client'] for q in table(DELIVERY/'requirements.csv')),
          'fr-8 scope')
    stamp = mark(sorted(t['id'] for t in tasks))
    return dict(schema=fr.SCHEMA, suite=stamp, tasks=tasks), cases, held


def registry():
    """Check both sealed registries against the original obligations, including their ordering."""
    doc, _, items = derive()
    check(doc['suite'] == PIN and PIN != FR7 and packed(doc) == read(RELEASE / 'suite.json')
          and jsonlines(items) == read(RELEASE / 'heldout.jsonl'), 'fr-8 registry drift')
    return doc, index(items)


def sums():
    paths = {DELIVERY / 'SHA256SUMS', RW / 'dataset_fr8.py'}
    for d in [RW / ('P5.%d' % n) for n in range(140, 146)] + [RW / 'rw119/semantic']:
        paths.update(f for f in d.iterdir() if f.is_file() and f.name != 'SHA256SUMS')
    return ''.join(sha(read(p)) + '  ' + p.relative_to(ROOT).as_posix() + '\n' for p in sorted(paths)).encode()


def catalog():
    from .scope import coverage, review_rows
    from .report import render
    doc, cases, held = derive()
    check(doc['suite'] == PIN, 'fr-8 suite pin')
    entries = index(cases)
    goals, by_target = coverage(entries, index(held))
    reqs = []
    for q in table(DELIVERY / 'requirements.csv'):
        i, b = q['a_id'], q['binding']
        rule = by_target[b]
        check(rule['a_id'] == i and q['slot'].rsplit('/', 1)[0] == rule['goal']
              and q['selector'] == rule['selector'] and q['contract'] == entries[i]['fr7_contract'],
              'wrong target mapping ' + b)
        reqs.append(dict(q, contract=entries[i]['contract'], goal=rule['goal'], observation=rule['check']))
    check(len(index(reqs, 'binding')) == len(by_target) == 456, 'missing or extra targets')
    prior = load(DELIVERY / 'manifest.json')
    counts = dict(prior['counts'], semantic_components=sum(r['subchecks'] for r in cases),
                  preserve=248, correct=3, inherited=124, supplements=127,
                  primary_observations=172, focus_observations=8, additional_corrections=1)
    progress = dict(registered=len(goals), by_scope=Counter(q['复核范围'] for q in goals),
                    paired_assertions=180, positive_processes=756, false_rejections=0,
                    contrast_processes=360, detected=360, fresh_builds=252,
                    fresh_positives=252, fresh_contrasts=360, fresh_disagreements=0,
                    separate_corrections=['A-089'], reference_only=['A-001', 'A-037', 'L-005'],
                    disputed=['A-005', 'L-054'], independent_human_review=False)
    manifest = dict(release=RELEASE.name, scorer=VERSION, default_scorer=sc.ACTIVE, suite=PIN, schema=fr.SCHEMA,
                    status='opt_in', parent_suite=FR7, baseline_commit=TAG, counts=counts, calibration=progress,
                    method_trials=0, method_repair_rate=None, original_prefix_sha256=prior['original_prefix_sha256'],
                    files=dict(prior['files'], legacy='../P5.139/legacy62.csv', goals='coverage.zh.csv',
                               offline_review='index.html', isolation_audit='isolation.json',
                               clean_rebuild='reproduction.json', acceptance='acceptance.json',
                               protocol='../P5.141/goals.jsonl', changes_by_task='index.zh.csv',
                               maintenance='../P5.140/maintenance.jsonl'))
    rows = review_rows(cases, goals)
    return {'suite.json': packed(doc), 'tasks.jsonl': jsonlines(cases), 'heldout.jsonl': jsonlines(held),
            'requirements.csv': csvbytes(reqs), 'units.csv': read(DELIVERY / 'units.csv'),
            'coverage.zh.csv': csvbytes(goals), 'index.zh.csv': csvbytes(rows), 'index.html': render(rows, goals),
            'manifest.json': packed(manifest)}
