"""Offline contract tests. Does not build a candidate or manufacture passing receipts."""
from collections import Counter
from functools import partial
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from runner import runtime, targets
from runner.targets import cargo
from rw119 import fr7, score
from rw119.common import series, index, mark, parse, sha
from rw119.semantic import release, scoring


class TargetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = index(fr7.tasks())
        suite, cls.held = release.registry()
        cls.new = index(suite['tasks'])
        cls.slots = {i: [q for q in fr7.checks(t) if q['kind'] == 'target']
                     for i, t in cls.old.items()}

    def test_same_targets_both_protocols(self):
        result = targets.verify()
        self.assertEqual(result['configurations'], 456)
        self.assertEqual(result['external_by_series'], {'A': 256, 'L': 194})
        self.assertEqual(result['local_tasks'], ['R-105'])
        self.assertEqual(self.old.keys(), self.new.keys())
        unique = set()
        for i, task in self.new.items():
            expected = [q for q in task['requirements'] if q['kind'] == 'target']
            self.assertEqual([{k: q[k] for k in ('kind', 'slot', 'binding')}
                              for q in self.slots[i]], expected)
            unique.update(q['binding'] for q in expected)
        self.assertEqual(len(unique), 456)

    def test_upstream_command_identity(self):
        profiles = set()
        for q in self.slots['R-105']:
            self.assertTrue(targets.available('R-105', q))
            flags, lock, protected = targets._materials(q)
            self.assertTrue(protected.startswith(b'#[cfg(test)]'))
            self.assertEqual(q['lock'], sha(lock))
            self.assertEqual(q['recipe'], mark([targets._COMMAND, flags, '', q['environment'],
                                               q['profile'], q['client']]))
            profiles.add(q['profile'])
        self.assertEqual(profiles, {'release-%s-seed%d' % (m, n)
                                    for m in ('SB', 'TB') for n in range(3)})

    def test_altered_or_foreign_registration_rejected(self):
        q, other = self.slots['R-105'][:2]
        for key in ('binding', 'slot', 'client', 'environment', 'profile', 'recipe',
                    'lock', 'selector', 'inventory', 'count'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                targets.available('R-105', {**q, key: None})
        with self.assertRaises(ValueError):
            targets.available('R-105', dict(q, binding='0' * 64))
        with self.assertRaises(ValueError):
            targets.available('R-001', q)
        with self.assertRaises(ValueError):
            targets.available('R-105', dict(q, recipe=other['recipe']))

    def test_existing_semantic_environment_routes(self):
        inherited = [part for i, item in self.held.items() if series(i) == 'L'
                     for part in item['inherited']['parts']]
        profiles = Counter(cargo.registered(part['profile'], part['environment'])[0]
                           for part in inherited)
        self.assertEqual(sum(profiles.values()), 34)
        self.assertEqual(set(profiles), set(cargo.environments()))
        with self.assertRaises(ValueError):
            cargo.registered('release-native', '0' * 64)

    def test_external_slots_are_unmeasured_in_both_parsers(self):
        # No source tree or process runner is available to these checks.
        with tempfile.TemporaryDirectory() as tmp:
            storage = Path(tmp).resolve()
            reports = set()
            for i, slots in self.slots.items():
                ctx = SimpleNamespace(i=i, capture=partial(runtime.capture, storage))
                for q in slots:
                    if targets.available(i, q):
                        continue
                    result = targets.measure(ctx, q)
                    self.assertEqual(set(result), {'state', 'report'})
                    self.assertEqual(result['state'], 'not_run')
                    report = parse(score.raw_stream(storage, result['report']))
                    self.assertEqual((report['a_id'], report['binding']), (i, q['binding']))
                    reports.add(result['report'])
                    record = dict(a_id=i, slot=q['slot'], binding=q['binding'], measurement=result)
                    self.assertEqual(score.evidence_status(self.old[i], record, storage, True), 'not_run')
                    self.assertEqual(scoring.status(self.old[i], self.held[i], record, storage), 'not_run')
            self.assertEqual(len(reports), 450)
            last = storage / 'objects' / record['measurement']['report']
            last.write_bytes(b'changed report')
            with self.assertRaises(ValueError):
                score.evidence_status(self.old[record['a_id']], record, storage, True)


if __name__ == '__main__':
    unittest.main()
