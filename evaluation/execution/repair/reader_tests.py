"""Cross-check the standalone reader against each frozen consumer using in-memory fixtures only."""
import importlib.util, unittest
from population import *
from copy import deepcopy
import score as sc
import compile_score as cs
from fr_tests import TEST_RUN

spec=importlib.util.spec_from_file_location('independent_result_reader',dest(89)/'reader.py')
standalone=importlib.util.module_from_spec(spec)
spec.loader.exec_module(standalone)
def sample(version,limit=None):
    if version=='compile':
        items=sorted(SCORES)[:limit]
        schema,pin,judge=cs.STATIC,cs.SUITE,cs.score
    else:
        ts=sc.suite(version)
        items=[t['a_id']for t in ts][:limit]
        schema,pin,judge=sc.fr.SCHEMA,sc.RELEASES[version][1],lambda doc:sc.score(ts,doc)
    data=dict(schema=schema,suite=pin,run=TEST_RUN,submissions=[
             dict(a_id=i,state='no_patch',method_receipt=fingerprint(['test-only',i])) for i in items])
    return judge(data)
class PublicReports(unittest.TestCase):
    def test_all(self):
        for name in [*sc.LEGACY_RELEASES,'compile']:
            for n in [0,7,63,110]:
                with self.subTest(scope=name,submitted=n):
                    record=sample(name,n)
                    out=standalone.recount(record)
                    self.assertEqual(out['failed'],min(n,record['denominator']))
                    self.assertEqual(out['version'],name)
    def test_unresolved(self):
        base=sample('fr-6',109)
        for k,value in [('rate',0),('denominator',109),('failed',108),('group_macro_rate',0),('unresolved',[])]:
            other=dict(base)
            other[k]=value
            with self.assertRaises(ValueError):standalone.recount(other)
    def test_subset_drift(self):
        base=sample('fr-6')
        self.assertEqual({k:q['denominator']for k,q in base['by_calibration'].items()},
                         dict(paired=76,original_only=31,archived_summary=3))
        base['by_calibration']['archived_summary']['fixed']=1
        with self.assertRaises(ValueError):standalone.recount(base)
    def test_wrong_role(self):
        data=sample('fr-6',1)
        data['results'][0]['role']='maintenance'
        with self.assertRaises(ValueError):standalone.recount(data)
    def test_twice(self):
        data=sample('fr-5',2)
        data['results'].append(data['results'][0])
        with self.assertRaises(ValueError):standalone.recount(data)
    def test_compile_isolation(self):
        data=sample('compile')
        data['runtime_FR_credit']=4
        with self.assertRaises(ValueError):standalone.recount(data)
    def test_none_is_not_zero(self):
        data=sample('compile',3)
        data['compile_rate']=0
        with self.assertRaises(ValueError):standalone.recount(data)
    def test_group_consistency(self):
        data=sample('fr-6')
        data['groups'].pop()
        with self.assertRaises(ValueError):standalone.recount(data)

if __name__=='__main__':unittest.main()
