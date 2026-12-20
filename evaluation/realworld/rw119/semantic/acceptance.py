"""Rebuild all six stages and exercise missing, negative and complete adjudication states offline."""
from . import boundaries, calibration, isolation, rebuild, replay, reproduction
from .controls import BULK
from .release import RELEASE, VERSION, PIN, catalog, fr, registry, sc, sums
from .scoring import Round
from ..common import check, index, load, mark, verify_files
from .. import delivery


def decision_matrix():
    """Synthetic statuses for the unchanged denominator logic. Never write any candidate results."""
    doc, held = registry()
    tasks = index(doc['tasks'])
    run = mark(['logic-only', PIN])
    count = 0
    for t in sc.suite('fr-7'):
        i = t['a_id']
        v = fr.trial(t, 'method', run, mark(['dummy', i]), mark(['synthetic-selection', i]))
        reqs = fr.validate(t)
        goal = next(q['slot'] for q in reqs.values() if q['kind'] == 'target')
        check(tasks[i]['requirements'].count(reqs[goal]) == 1 and held[i]['supplements'], 'suite shape')
        for target, semantic, expected in (
                ('pass', 'pass', 'pass'),
                ('pass', None, 'unresolved'),
                ('pass', 'behavior_changed', 'failed_semantic'),
                ('pass', 'infra_error', 'unresolved'),
                ('program_abort', 'pass', 'failed_target'),
                (None, 'pass', 'unresolved'),
                ('program_abort', 'wrong_result', 'failed_semantic_and_target'),
                ('program_abort', 'invalid_measurement', 'unresolved')):
            items = []
            for slot, q in reqs.items():
                result = {goal: target, 'heldout': semantic}.get(slot, 'pass')
                if result is not None:
                    items.append(fr.observation(t, v, q, result, mark([tasks[i]['id'], slot, result])))
            decision = fr.decide(t, v, items)
            check(decision['outcome'] == expected and decision['credit'] is
                  (None if expected == 'unresolved' else expected == 'pass'), 'missing-data logic ' + i)
            count += 1
    empty = Round(dict(schema=fr.SCHEMA, suite=PIN, run=run, submissions=[]))
    result = empty.score()
    check(len(result['unresolved']) == len(result['missing']) == 119
          and result['rate'] is None and result['group_macro_rate'] is None
          and all(r['rate'] is None for r in result['by_source'].values()) and count == 952,
          'empty method record')
    return count


def verify(root=None):
    before = delivery.verify(root)
    check(before['scorer'] == sc.ACTIVE == 'fr-7' and before['semantic_components'] == 124,
          'unexpected baseline')
    # The combined scan also rechecks the pilot rows, its bodies and its assertion IDs.
    calibration.validate(calibration.CALIBRATION)
    measured = calibration.validate(BULK, root)
    independent = rebuild.verify(root)
    focus = boundaries.verify(root)
    isolation.verify(root)
    third = reproduction.verify(root)
    verify_files(RELEASE, catalog())
    summary = load(RELEASE / 'manifest.json')
    outcomes = decision_matrix()
    verify_files(RELEASE, {'SHA256SUMS': sums()})
    totals = summary['calibration']
    check(totals['positive_processes'] == measured['positive_processes'] + focus['positive_processes']
          and totals['detected'] == measured['detected'] + focus['contrasts']
          and totals['fresh_builds'] == independent['native_builds'] + 2*focus['paired_additions']
          and totals['fresh_contrasts'] == independent['contrast_replays'] + focus['contrasts'],
          'inconsistent counts')
    result = dict(verified=True, release=RELEASE.name, scorer=VERSION, suite=PIN, default_scorer=sc.ACTIVE,
                  controlled=bool(root), synthetic_decisions=outcomes, counts=summary['counts'],
                  calibration=totals, final_reproduction={k: third[k] for k in ('endpoints', 'processes', 'different')},
                  frozen_prefix_checks=before['byte_prefix_checks'],
                  method_trials=0, method_repair_rate=None)
    if root:
        result['controlled_files'] = reproduction.controlled_inventory(root)
        result['fr7_replay'] = before['replay']
        result['fr8_replay'] = replay.verify(root)
    return result
