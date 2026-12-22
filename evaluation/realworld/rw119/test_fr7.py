"""Offline regression tests. Synthetic whitespace edits are never built, run or sent."""
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rw119 import fr_core as fr, score, handoff, fr7
from rw119.common import (SCORING, EVIDENCE, BEHAVIOR, ids, mark, check, index, packed, read, sha)


def envelope():
    return dict(schema=fr.SCHEMA, suite=fr7.PIN, run=mark('fr-7/offline-tests'), submissions=[])


def fixture(t):
    boundary, visible, _, _ = fr7.project(fr7.masks(t['a_id']))
    candidates = [(len(visible[n]), n) for n, q in boundary['files'].items() if q['editable']]
    name = min(candidates)[1]
    j = boundary['files'][name]['editable'][0][0] - 1
    source = visible[name].decode()
    lines = source.split('\n')
    lines[j] = lines[j][:-1] + ' \r' if lines[j].endswith('\r') else lines[j] + ' '
    h = dict(source_file=name, original_code=source, original_report=dict(passed=False),
             attempts=[dict(status='miri_passed', fixed_code='\n'.join(lines), miri_report=dict(passed=True))])
    return dict(a_id=t['a_id'], histories=[h])


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = score.suite()
        cls.by = index(cls.tasks)

    def test_default_and_identity(self):
        self.assertEqual(score.ACTIVE, 'fr-7')
        self.assertEqual(packed(dict(schema=fr.SCHEMA, suite=fr7.PIN, tasks=self.tasks)), read(SCORING/'suite.json'))
        self.assertEqual(len(self.tasks), 119)
        self.assertEqual(len({t['group'] for t in self.tasks}), 111)
        goals = ids(EVIDENCE/'targets.jsonl', 'binding')
        self.assertEqual(len({(x['a_id'], x['selector']) for x in goals.values()}), 172)
        all_targets, semantic = [], []
        for t in self.tasks:
            fr.validate(t)
            for q in t['requirements']:
                (all_targets if q['kind'] == 'target' else semantic).append(q['binding'])
        self.assertEqual(len(all_targets), 456)
        self.assertEqual(set(all_targets), set(goals))
        self.assertEqual(len(set(semantic)), 119)
        self.assertEqual(sum('@' in x['slot'] for x in goals.values()), 24)
        self.assertEqual(len({t['id'] for t in self.tasks}), 119)

    def test_legacy_identity_rejects_unlisted_or_changed_tasks(self):
        for key, value in [('a_id', 'R-000'), ('reference', None), ('input', mark('altered'))]:
            t = deepcopy(self.by['R-103'])
            t[key] = value
            t.pop('id')
            with self.assertRaises(ValueError):
                fr.validate(fr.seal(t))
        with self.assertRaises(ValueError):
            score.allowed_suite(self.tasks[:-1], fr7.PIN)

    def test_unresolved_no_score_and_no_partial_denominator(self):
        env = envelope()
        r = score.score(self.tasks, env)
        self.assertEqual((r['denominator'], len(r['unresolved']), r['rate'], r['group_macro_rate']),
                         (119, 119, None, None))
        self.assertEqual([r['by_source'][k]['denominator'] for k in 'AL'], [90, 29])
        env['submissions'] = [dict(a_id=i, state='no_patch', method_receipt=mark(['fixture', i]))
                              for i in self.by]
        r = score.score(self.tasks, env)
        self.assertEqual((r['failed'], r['rate'], r['group_macro_rate']), (119, 0, 0))
        env['submissions'].pop()
        self.assertIsNone(score.score(self.tasks, env)['rate'])
        env['submissions'].append(env['submissions'][0])
        with self.assertRaises(ValueError):
            score.score(self.tasks, env)

    def test_full_prepare_and_handoff(self):
        env = envelope()
        env['submissions'] = [fixture(t) for t in self.tasks]
        request, _, _ = handoff.prepare_envelope(env, 'fr-7')
        audit = handoff.audit(env, request, 'fr-7')
        self.assertEqual((audit['verified'], audit['executions']), (119, 0))
        self.assertEqual(sum(x['required'] for x in audit['bindings']), 575)
        result = score.score(self.tasks, env)
        self.assertEqual(len(result['unresolved']), 119)
        # Pinned CLI digests for the English release and synthetic histories.
        self.assertEqual(sha(packed(request)),
                         'f6fc0844faff9d66390421107d385fd7095953cd8b6a03624dd68f17648f0494')
        self.assertEqual(sha(packed(audit)),
                         '969a195c778d9cea1558f79ee25819b78b7557c45dbac8ba27dcacb903cdc5da')
        self.assertEqual(sha(packed(result)),
                         'b2b92f13945bea77fe406a5b8fb7ec59cf9433c3463f3e1eb5719482c296e6c8')
        self.assertEqual(request['method_failures'], [])

    def test_mixed_request_and_protected_edit(self):
        env = envelope()
        t = self.by['R-105']
        env['submissions'] = [fixture(t)]
        request, _, _ = handoff.prepare_envelope(env, 'fr-7')
        request['requests'][0]['requirements'].pop()
        with self.assertRaises(ValueError):
            handoff.audit(env, request, 'fr-7')
        n = 'src/compact1/number.rs'
        _, visible, _, original = fr7.project(fr7.masks('R-105'))
        lines = visible[n].decode().split('\n')
        j = original[n][:original[n].rfind(b'#[cfg(test)]')].count(b'\n')
        lines[j] = 'changed locked line'
        h = env['submissions'][0]['histories'][0]
        h.update(source_file=n, original_code=visible[n].decode())
        h['attempts'][0]['fixed_code'] = '\n'.join(lines)
        self.assertEqual(score.submit(self.tasks, env)[1]['R-105']['state'], 'invalid_edit')
        h['original_code'] += ' '
        with self.assertRaises(ValueError):
            score.submit(self.tasks, env)

    def test_missing_heldout_and_reused_evidence(self):
        t = self.by['R-093']
        v = fr.trial(t, 'method', mark('unit test'), mark('test tree'), mark('selection'))
        obs = [fr.observation(t, v, q, 'pass', mark(['unit test', q])) for q in t['requirements']]
        self.assertTrue(fr.decide(t, v, obs)['credit'])
        self.assertIsNone(fr.decide(t, v, obs[:-1])['credit'])
        self.assertIsNone(fr.decide(t, v, obs[1:])['credit'])
        with self.assertRaises(ValueError):
            fr.decide(t, v, obs + obs[:1])
        q = t['requirements'][-1]
        row = dict(**q, measurement=dict(state='all_of', parts=[{}]))
        with self.assertRaises(ValueError):
            score.evidence_status(t, row, None, True)

    def test_all_components_must_match(self):
        h = ids(BEHAVIOR/'heldout.jsonl')
        self.assertEqual(sum(len(e['parts']) for e in h.values()), 124)
        for i in ('R-093','R-096','R-097','R-102','R-105'):
            row = h[i]
            self.assertTrue(any(p['rule'] == 'preserve' for p in row['parts']))
            test = dict(binding=row['binding'], measurement=dict(state='all_of', parts=row['parts']))
            for result in ('pass', 'behavior_changed', 'invalid_measurement'):
                def measure(t, doc, part):
                    return result if part == row['parts'][-1] else 'pass'
                self.assertEqual(fr7.semantic_result(self.by[i], test, measure), result)
        self.assertEqual(h['R-105']['parts'][0]['count'], 4)
        self.assertNotEqual(h['R-103']['parts'][0]['registered_lock'], h['R-103']['parts'][0]['lock'])

    def test_external_pin_and_unresolved_batch(self):
        env = envelope()
        env['submissions'] = [fixture(self.by['R-103'])]
        request, _, _ = handoff.prepare_envelope(env, 'fr-7')
        item, = request['requests']
        with tempfile.TemporaryDirectory() as d:
            store = Path(d).resolve()
            (store/'objects').mkdir()
            raw = b'unit test: unavailable'
            (store/'objects'/sha(raw)).write_bytes(raw)
            rows = [dict(a_id=item['a_id'], trial=item['trial'], task=item['task'], source=item['source'],
                         slot=q['slot'], binding=q['binding'], measurement=dict(state='not_run', report=sha(raw)))
                    for q in item['requirements']]
            manifest = dict(schema=fr.SCHEMA, run=env['run'], suite=fr7.PIN,
                            request=mark(request), observations=rows)

            def submit(pin=None):
                data = packed(manifest)
                (store/'manifest.json').write_bytes(data)
                return score.score(self.tasks, env, store, pin or sha(data))

            self.assertIsNone(submit()['rate'])
            with self.assertRaises(ValueError):
                submit(mark('other pin'))
            rows[0]['source'] = mark('other tree')
            with self.assertRaises(ValueError):
                submit()
            rows[0]['source'] = item['source']
            rows.append(rows[0])
            with self.assertRaises(ValueError):
                submit()

    def test_mismatched_environment_and_empty_output(self):
        t = self.by['R-100']
        q = t['requirements'][0]
        meta = dict(fr7.target('R-100', q), code=0)
        row = dict(slot=q['slot'], binding=q['binding'])
        for stdout in (b'', b'test result: ok. 0 passed; 0 failed;'):
            self.assertFalse(fr7.observed(t, row, meta, stdout, None))
        for k in ('environment','lock','profile','recipe','selector','client'):
            with self.assertRaises(ValueError):
                fr7.observed(t, row, dict(meta, **{k:mark('wrong')}), b'', None)


if __name__ == '__main__':
    unittest.main()
