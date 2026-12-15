import unittest
from pathlib import Path
from provenance import load, public
from audit import further

SITE = Path(__file__).resolve().parent


class Review(unittest.TestCase):
    def setUp(self):
        self.rows = load(SITE/'evidence.csv')
        self.meta = load(SITE/'catalog.json')

    def reject(self):
        with self.assertRaises(ValueError):
            public(6, self.rows, self.meta)

    def test_valid(self):
        self.assertEqual(len(public(6,self.rows,self.meta)),8)

    def test_case_substitution(self):
        self.rows[3] = self.rows[4]
        self.reject()

    def test_cross_copy(self):
        self.rows[0]['same_artifact'] = '0'
        self.reject()

    def test_no_lock(self):
        self.rows[0]['extra_ref_with_lock'] = '0'
        self.reject()

    def test_view_inflation(self):
        self.rows[0]['reference_views'] = '3'
        self.reject()

    def test_extra_receipt(self):
        self.rows[2]['p4_receipt_objects'] = '5'
        self.reject()

    def test_inventory_change(self):
        self.meta['new_original_names'] = 1
        self.reject()

    def test_missing_role_projection(self):
        d = {r['a_id']:{k:int(v) for k,v in r.items() if k!='a_id'} for r in self.rows}
        d['A-035']['unique_projection'] = 0
        with self.assertRaises(ValueError):
            further(d)


if __name__ == '__main__':
    unittest.main()
