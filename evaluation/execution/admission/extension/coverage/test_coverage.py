"""Static checks with malformed evidence copies. Does not execute clients."""
import unittest
from checks import P,csv_data,json,validate
from locks import verify,locked
from audit import join


class Evidence(unittest.TestCase):
    def setUp(self):
        self.obs=json.loads((P/'receipts.json').read_bytes())
        self.pins=csv_data(P/'bindings.csv')
        self.edges=csv_data(P/'logging.csv')

    def test_snapshot(self):
        for name,b in join().items():self.assertEqual((P/name).read_bytes(),b)

    def test_private_reused(self):
        self.obs["rows"][0]["runs"][1]=self.obs["rows"][0]["runs"][0]
        with self.assertRaises(ValueError):validate(self.obs)

    def test_different_client(self):
        self.obs["rows"][1]["control_sha256"]='f'*64
        with self.assertRaises(ValueError):validate(self.obs)

    def test_stage_failure(self):
        self.obs["rows"][1]["phases"][2]["exit_code"]=1
        with self.assertRaises(ValueError):validate(self.obs)

    def test_immutable_archive(self):
        self.obs["rows"][2]["archive_sha256"]="1"*64
        with self.assertRaises(ValueError):validate(self.obs)

    def test_ambiguous_lock(self):
        with self.assertRaises(ValueError):locked({"dependencies":["log 1","log 2"]},"log")

    def test_cross_track_version(self):
        next(x for x in self.pins if x['a_id']=='A-078')['pin']='0.1.0'
        with self.assertRaises(ValueError):verify(self.pins,self.edges)

    def test_feature_scope(self):
        next(x for x in self.pins if x['a_id']=='A-082')['feature']='optional'
        with self.assertRaises(ValueError):verify(self.pins,self.edges)

    def test_mistaken_edge(self):
        next(x for x in self.edges if x['side']=='reference')['subject_to_log']=1
        with self.assertRaises(ValueError):verify(self.pins,self.edges)

    def test_approval_not_granted(self):
        self.obs['approved']=True
        with self.assertRaises(ValueError):validate(self.obs)


if __name__=='__main__':
    unittest.main()
