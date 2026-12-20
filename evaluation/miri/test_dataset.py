"""Regression checks for the offline, public Miri dataset. No Rust execution."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calibration
import corpus as c
import dataset as d


class Dataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.rows, cls.stats, cls.files = d.load()
        cls.history = d.select(cls.rows, 'historical')
        cls.semantic = d.select(cls.rows, 'semantic')
        cls.by_id = {r['id']: r for r in cls.history}
        cls.variants = [json.loads(s) for s in cls.files['variants.jsonl'].splitlines()]

    def test_frozen_membership(self):
        d.check(self.files)
        self.assertEqual(list(self.by_id), [f'M-{i:03d}' for i in range(1, 439)])
        self.assertEqual(len(self.semantic), 423)
        self.assertEqual(len(self.variants), 489)
        self.assertEqual(len(self.stats['historical']['categories']), 18)
        ids = {r['case_id'] for r in self.semantic}
        self.assertEqual(ids, {json.loads(row)['case_id'] for row in self.files['semantic.jsonl'].splitlines()})
        self.assertEqual(self.stats['filtered'], dict(directory=29, filename=12, missing_main=3, extern_block=21))

    def test_expectations(self):
        self.assertEqual(len(d.select(self.rows, 'historical', True)), 419)
        self.assertEqual(len(d.select(self.rows, 'semantic', True)), 409)
        self.assertEqual(self.stats['semantic']['ui_variants'], 472)
        self.assertEqual(self.stats['historical']['ui_expectations']['ub'], 470)
        self.assertEqual({r['expected'] for r in self.variants if r['id'] == 'M-373'}, {'ub', 'unsupported'})
        self.assertEqual(self.by_id['M-373']['expected'], 'mixed')
        for v in self.variants:
            self.assertEqual(c.sha(self.data[v['stderr']]), v['sha256'])

    def test_directives(self):
        self.assertEqual(self.by_id['M-055']['directives']['ignore_bitwidth'], ['64'])
        self.assertEqual(self.by_id['M-127']['directives']['only_target'], ['x86_64'])
        self.assertEqual(self.by_id['M-127']['directives']['ignore_target'], ['x86_64-apple-darwin'])
        flags = {r['revision']: r['flags'] for r in self.variants if r['id'] == 'M-120'}
        self.assertEqual(flags, dict(stack=[], tree=['-Zmiri-tree-borrows'], none=['-Zmiri-disable-stacked-borrows']))
        self.assertEqual(c.directives('//@compile-flags:-C panic=abort')['compile_flags'], ['-C', 'panic=abort'])
        with self.assertRaises(ValueError):
            c.directives('//@[missing]compile-flags: -Dunused')

    def test_same_source_groups(self):
        groups = {r['id']: r['input_group'] for r in self.history if r['id'] != r['input_group']}
        self.assertEqual(groups, {'M-243': 'M-242', 'M-361': 'M-274'})
        self.assertEqual(self.stats['semantic']['input_groups'], 421)
        self.assertEqual(self.stats['historical']['input_groups'], 436)
        self.assertEqual(len({r['input_sha256'] for r in self.history}), 437)

    def test_upstream_comparison(self):
        later = self.stats['comparison']
        self.assertEqual(later['same'] + later['changed'] + later['absent'], 503)
        self.assertEqual(later['same'] + later['changed'] + later['added'], 566)
        self.assertEqual(self.stats['historical']['upstream_change'], dict(absent=7, changed=75, same=356))

    def test_calibration(self):
        a = self.stats['semantic_calibration']
        self.assertEqual([a[k] for k in ('tests', 'passed_profiles', 'controls')], [1269, 601, 1692])
        self.assertEqual([a[k] for k in calibration.REJECTIONS], [1510, 70, 107, 5])
        self.assertEqual([a[k] for k in calibration.RUNS], [2145, 111, 148])
        self.assertEqual(self.by_id['M-109']['semantic']['build_failed'], 4)
        self.assertEqual(sum(x['semantic']['test_failed'] > 0 for x in self.semantic), 422)
        for status in ('timeout', 'not_evaluable'):
            with self.assertRaises(ValueError):
                calibration.classify(dict(status=status))
        with self.assertRaises(ValueError):
            calibration.classify(dict(status='compile_fail', passed=False, stdout_tail='', stderr_tail='',
                                      returncode=101))

    def test_reject_unknown_or_excluded(self):
        for ids in [['M-001'], ['M-002', 'M-002'], ['../M-002'], ['M-999']]:
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                d.select(self.rows, 'semantic', ids=ids)
        with self.assertRaises(ValueError):
            d.select(self.rows, 'semantic', only_ub=True, ids=['M-373'])

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'inputs'
            result = d.export(target, self.data, self.history)
            self.assertEqual(result['cases'], 438)
            inventory = (target / 'inputs.jsonl').read_bytes()
            self.assertEqual(c.sha(inventory), '2db5275041a40b797fba30f87ea80a920c418e5546bf19c526d9956389227cea')
            expected = {'inputs.jsonl', *c.LICENSES}
            helpers = 0
            for line in inventory.splitlines():
                row = json.loads(line)
                self.assertEqual(set(row), {'id', 'entry', 'edition', 'sha256'})
                expected.add(row['entry'])
                src = target / row['entry']
                self.assertEqual(c.sha(src.read_bytes()), self.by_id[row['id']]['input_sha256'])
                text = src.read_text(encoding='utf-8')
                self.assertNotIn('//', text)
                self.assertNotIn('/*', text)
                module = re.search(r'#\[path = "([^"]+)"\]', text)
                if module:
                    helpers += 1
                    base = target / row['id'] / 'utils'
                    self.assertEqual((src.parent / module[1]).resolve(), base.resolve() / 'mod.rs')
                    for name in c.SUPPORT:
                        expected.add(row['id'] + '/utils/' + name)
                        self.assertEqual((base / name).read_bytes(), self.data['tests/utils/' + name])
            self.assertEqual(helpers, 6)
            self.assertEqual(expected, {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()})
            with self.assertRaises(ValueError):
                d.export(target, self.data, self.history)
        with self.assertRaises(ValueError):
            d.export(c.ROOT / 'do-not-create', self.data, self.history)

    def test_reject_changes(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(c, 'RELEASE', Path(tmp)):
            d.check(self.files, write=True)
            bad = Path(tmp) / 'cases.jsonl'
            bad.write_bytes(b'{}\n')
            with self.assertRaises(ValueError):
                d.check(self.files)
            bad.unlink()
            bad.symlink_to(Path(tmp) / 'semantic.jsonl')
            with self.assertRaises(ValueError):
                d.check(self.files, write=True)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(c, 'SOURCE', Path(tmp)):
            with self.assertRaises(ValueError):
                c.source_files()


if __name__ == '__main__':
    unittest.main()
