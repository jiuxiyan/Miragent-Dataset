"""Check the original-identity ledger and its ceilings without private inputs."""
from final_status import *
import unittest

class Status(unittest.TestCase):
    def test_cargo_lookup_only_for_controlled_rebuild(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from locked import registry_index
        with TemporaryDirectory()as d,patch.object(Path,'home',return_value=Path(d)):
            self.addCleanup(registry_index.cache_clear)
            registry_index.cache_clear()
            with self.assertRaises(ValueError):registry_index()
            first=Path(d)/'.cargo/registry/index/index.crates.io-example'
            first.mkdir(parents=True)
            self.assertEqual(registry_index(),first)
            registry_index.cache_clear()
            first.with_name('index.crates.io-second').mkdir()
            with self.assertRaises(ValueError):registry_index()

    def test_ceiling(self):
        self.assertEqual(bounds(SIX,set(),[])['ceiling'],114)
        self.assertEqual(bounds(SIX,{'A-002'},[])['ceiling'],114)
        self.assertEqual(bounds(SIX,{'A-002','A-003'},[])['ceiling'],113)
        self.assertEqual(bounds(set(),set(),[])['ceiling'],120)
        self.assertEqual(bounds(SIX-{'A-002'},{'A-003'},[])['ceiling'],114)

    def test_conflicting_or_multiple_credits(self):
        for active in [['A-002'],['A-119','A-119'],['DEMO1']]:
            with self.assertRaises(ValueError):bounds(SIX,set(),active)

    def test_restore(self):
        v=bounds(SIX,set(),sorted(IDS-SIX))
        self.assertEqual((v['active'],v['gap_to_114'],v['gap_to_120']),(114,0,6))
        self.assertEqual(bounds(set(),set(),list(IDS))['gap_to_120'],0)

    def test_prior_cohorts(self):
        rows=index()
        c=keyed(summary_tables(rows)[0],'cohort')
        self.assertEqual([c[k]['minimum_for_114']for k in ('runtime','prior_blocked','no_historical_target','unregistered')],
                        [110,44,74,69])
        self.assertEqual(c['compile']['minimum_if_six_missing'],4)
        self.assertEqual(c['all']['missing_entry'],6)
        self.assertTrue(SIX<=BLOCKED&NO_TARGET&UNREG)

    def test_disputes(self):
        d=keyed(index())
        self.assertEqual(d['A-116']['G4_review'],'output_differs')
        self.assertEqual(d['A-089']['G4_review'],'assertion_differs')
        self.assertEqual(d['A-054']['G4_review'],'native_only')
        self.assertEqual(d['A-072']['G4_review'],'library_compile_blocked')
        self.assertEqual(sum(x['independent_clarification']for x in d.values()),17)

    def test_no_scalar_promotion(self):
        d=index()
        for field,wrong in [('ready','True'),('signed','True'),('decision','admit'),('active_frozen',True),
                           ('representative',d[0]['a_id']),('model_release','yes'),('G6_usage','unused')]:
            with self.assertRaises(ValueError):validate_index([dict(d[0],**{field:wrong}),*d[1:]])

    def test_no_stage_double_count(self):
        rows=index()
        with self.assertRaises(ValueError):validate_index(rows[1:]+[rows[1]])
        c,b=summary_tables(rows)
        for level in ('phase','batch'):
            self.assertEqual(Counter(i for r in b if r['level']==level for i in r['ids'].split()),Counter(IDS))

    def test_first_groups(self):
        first,priority=priorities(index())
        self.assertEqual({x['a_id']for x in first if x['group']=='A-061'},{'A-061','A-078','A-094'})
        self.assertEqual(sum(x['technical']=='True'for x in first),4)
        self.assertEqual([x['a_id']for x in priority if len(x['group_members'].split())>1],['A-099'])
        self.assertTrue(all(x['formal_credit']==0 for x in priority))

if __name__=='__main__':unittest.main()
