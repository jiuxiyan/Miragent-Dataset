"""Cross-check all local release paths without invoking historical inputs."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source_records import *
import unittest, tempfile
import reader, dataset, freeze, dashboard, materials, measure, acceptance, enrol
import test_intake, test_release

def check(private=False):
    if not private:
        compare({ROOT/'P5.67'/k:b for k,b in schedule(load(ROOT/'P5.67/sources.csv')).items()})
        for n in STEPS:
            enrol.build(n)
        measure.verify()
        materials.verify()
        acceptance.verify()
    report=freeze.verify(private=private)
    require(report['admitted']==report['normal_pairs']==114 and report['independent_approved']==0 and
        report['internal_technical']==4 and report['method_runs']==0 and report['repair_rate'] is None,
        'scope or population drift')
    require(dashboard.render()==original_bytes(ROOT/'P5.72/index.html'),'viewer out of date')
    previous=load(EX/'continuation/P5.47/summary.json')
    facts=load(ROOT/'P5.70/recovery.json')
    require(facts=={k:previous[k]for k in facts} and
            set(facts)==set(('mirrored_zips','mirrored_bytes','new_archives','matched_tables','missing_cases',
                             'nonrelease_queries','whole_object_hits','originals_recovered')),'different missing set')
    # Count independently from both original 120-id registries and the immutable technical packets.
    rows,stamp,base=dataset.open_release()
    ids={r['a_id']for r in rows}
    require(ids=={i for i in REGISTER if int(REGISTER[i]['entry_hashes'])>0}==
            {i for i in OLD if OLD[i]['original_entry']=='present'} and
            {i for i in ids if flag(PRIOR[i]['technical'])}==SCORES,'unrelated record or dropped source')
    for row in rows:
        i=row['a_id']
        require((row['case_id'],row['crate'],row['track'])==tuple(REGISTER[i][k]for k in ('case_id','crate','track'))
                and row['isolation_group']==OLD[i]['group'] and
                row['endpoints']['old']['archive']==TASKS[i]['source_sha256'] and
                row['endpoints']['reference']['archive']==TASKS[i]['reference_sha256'],'wrong registered identity')
    data,pointer=freeze.artifacts()
    require(all(original_bytes(base/k)==b for k,b in data.items()) and original_bytes(freeze.LATEST)==pointer,
            'non-deterministic release')
    tests=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromModule(mod) for mod in (test_intake,test_release))
    outcome=unittest.TextTestRunner(verbosity=1).run(tests)
    require(outcome.wasSuccessful()and not outcome.skipped,'tests failed or skipped')
    print(json.dumps(dict(version=dataset.VERSION,sha256=stamp,cases=len(ids),
              unique_groups=report['unique_groups'],matched_endpoints=report['acceptance_matches'],
              technical=report['internal_technical'],independent=report['independent_approved'],
              tests=outcome.testsRun,private=private),sort_keys=True))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private',action='store_true')
    check(p.parse_args().private)
