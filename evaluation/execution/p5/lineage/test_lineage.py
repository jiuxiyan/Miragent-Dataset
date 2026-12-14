"""Small graph, normalization and snapshot consistency checks. No historical programs."""
import csv
import importlib.util
import io
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('a120_p5_lineage', HERE / 'lineage.py')
lineage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(lineage)


class TestLineage(unittest.TestCase):
    def test_url(self):
        canon = lineage.repository
        self.assertEqual(canon('https://github.com/Example/Repo.git/'), canon('http://github.com/example/repo/tree/main/lib?x=1'))
        self.assertNotEqual(canon('https://github.com/owner/repo'), canon('https://codeberg.org/owner/repo'))
        for value in (None, '', 'https://github.com/advisories/abc', 'https://github.com.evil.invalid/user/project'):
            self.assertEqual(canon(value), '')

    def test_transitive_isolation_and_singletons(self):
        self.assertEqual(lineage.components(['b', 'a', 'd', 'c'], [('b', 'a'), ('c', 'b')]),
                         {'a': 'a', 'b': 'a', 'c': 'a', 'd': 'd'})

    def test_missing_metadata_and_declarations(self):
        def fake(i):
            return dict(crate=i, old='old'+i, ref='ref'+i, catalog='', published='', vcs='', root='',
                        fixes=set(), advisories=set(), family='example', track='runtime', batch='same')
        x, y = fake('a'), fake('b')
        self.assertEqual(lineage.links(x, y)[:2], (False, False))
        x['published'] = y['published'] = 'github.com/example/repo'
        self.assertEqual(lineage.links(x, y)[:2], (False, True))
        x['fixes'] = y['fixes'] = {'common'}
        self.assertEqual(lineage.links(x, y)[:2], (True, True))

    def test_static_rebuild(self):
        data = lineage.build()
        summary = json.loads(data['summary.json'])
        self.assertEqual(summary['additional_edges'], [['A-067', 'A-118']])
        self.assertEqual(summary['pairwise_comparisons'], 7140)
        self.assertEqual(summary['p4_groups'], 110)
        self.assertEqual(summary['isolation_groups'], 109)
        self.assertEqual(summary['tracks'], {'compile': 4, 'runtime': 116})
        rows = list(csv.DictReader(io.StringIO(data['assignments.csv'].decode('utf-8-sig'))))
        self.assertEqual(len(rows), 120)
        self.assertEqual({r['isolation_group'] for r in rows if r['a_id'] in {'A-067', 'A-118'}}, {'A-067'})
        self.assertEqual({r['task_merge'] for r in rows}, {'not_approved'})
        self.assertEqual({r['method_tuning'] for r in rows}, {'unknown'})
        self.assertIsNone(summary['independent_task_count'])
        self.assertFalse(summary['manual_signoff'])


if __name__ == '__main__':
    unittest.main()
