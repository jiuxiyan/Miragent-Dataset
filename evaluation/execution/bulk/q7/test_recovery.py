import unittest
from audit import SITE, further, load
from missing import check
from provenance import public


class Recovery(unittest.TestCase):
    def setUp(self):
        self.rows = load(SITE/'evidence.csv')
        self.meta = load(SITE/'catalog.json')
        self.m = {r['a_id']:{k:int(v) for k,v in r.items() if k!='a_id'} for r in self.rows}
        self.sources = load(SITE/'missing.csv')

    def test_valid(self):
        self.assertEqual(len(public(7,self.rows,self.meta)),50)
        further(self.m)

    def test_ambiguous_pairs(self):
        self.m['A-048']['distinct_manifest_pairs'] = 5
        with self.assertRaises(ValueError):
            further(self.m)

    def test_contradiction_does_not_create_evidence(self):
        self.m['A-036']['unique_projection'] = 1
        with self.assertRaises(ValueError):
            further(self.m)

    def test_cross_case_transfer(self):
        self.m['A-039']['entry_ids'] = 1
        with self.assertRaises(ValueError):
            further(self.m)

    def test_lost_control_role(self):
        self.m['A-111']['different_controls'] = 1
        with self.assertRaises(ValueError):
            further(self.m)

    def test_missing_lookup_omitted(self):
        with self.assertRaises(ValueError):
            check(self.sources[:-1])

    def test_source_changed(self):
        self.sources[0]['source_batch_matches'] = '1'
        with self.assertRaises(ValueError):
            check(self.sources)

    def test_digest_hit_requires_new_review(self):
        self.sources[-1]['whole_object_hits'] = '1'
        with self.assertRaises(ValueError):
            check(self.sources)


if __name__=='__main__':
    unittest.main()
