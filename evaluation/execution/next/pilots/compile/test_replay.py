"""Exercise mismatch handling on sanitized fixtures only."""
import copy
import unittest
import replay


class PairCheck(unittest.TestCase):
    def setUp(self):
        self.doc=replay.validate()

    def test_duplicate(self):
        self.doc['rows'][1]=self.doc['rows'][0]
        with self.assertRaises(ValueError):
            replay.verify(self.doc)

    def test_wrong_dependency(self):
        self.doc['rows'][0]['active']['conquer-util']['version']='0.0.0'
        with self.assertRaises(ValueError):
            replay.verify(self.doc)

    def test_new_feature(self):
        self.doc['rows'][-1]['active']['bytemuck']['features'].append("unexpected")
        with self.assertRaises(ValueError):
            replay.verify(self.doc)

    def test_diff_source(self):
        self.doc['rows'][2]['trees']['conquer-once']='0'*64
        with self.assertRaises(ValueError):
            replay.verify(self.doc)

    def test_time_only(self):
        changed=copy.deepcopy(self.doc)
        changed['rows'][0]['phases'][0]['elapsed_ms']+=3
        self.assertEqual(replay.normalized(self.doc),replay.normalized(changed))
        changed['rows'][0]['phases'][2]['code']=1
        with self.assertRaises(ValueError):
            replay.normalized(changed)


if __name__=="__main__":
    unittest.main()
