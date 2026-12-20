"""Portable release integrity, comparison, query and activation tests. Only temporary outputs."""
from pathlib import Path
import sys, unittest, tempfile, sqlite3, copy, json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import dataset as d
import feedback

ROWS,REF,RELEASE=d.open_release()
OBS=d.parse_table(d.get_bytes(RELEASE/'acceptance.csv'))
class Dataset(unittest.TestCase):
    def test_boundaries(self):
        status=d.summarise(ROWS)
        self.assertEqual((status['admitted'],status['normal_pairs'],status['acceptance_matches']),(114,114,228))
        self.assertEqual((status['internal_technical'],status['independent_approved'],status['method_runs']),(4,0,0))
        self.assertIsNone(status['repair_rate'])
        self.assertEqual(len(d.select(ROWS,complete_history=True)),53)
        self.assertEqual(len(d.select(ROWS,track='runtime')),110)
        self.assertFalse(d.select(ROWS,track='runtime',technical=True))
        self.assertEqual(len(d.select(ROWS,group='A-061')),3)
        self.assertEqual(d.summarise(d.select(ROWS,group='A-061'))['internal_technical'],1)
    def test_sqlite(self):
        with tempfile.TemporaryDirectory()as t:
            f=Path(t)/'bundle.sqlite'
            d.to_sqlite(f,ROWS)
            with self.assertRaises(ValueError):
                d.to_sqlite(f,ROWS)
            db=sqlite3.connect(f.as_uri()+'?mode=ro',uri=True)
            try:
                self.assertEqual(db.execute('SELECT COUNT(DISTINCT isolation_group) FROM cases').fetchone()[0],105)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM endpoints').fetchone()[0],228)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM internal_technical').fetchone()[0],4)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM normal_regression').fetchone()[0],114)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM four_historical_roles').fetchone()[0],53)
                self.assertEqual(db.execute('SELECT COUNT(*) FROM cases WHERE independent_approved').fetchone()[0],0)
                self.assertEqual([json.loads(v)for v, in db.execute('SELECT record_json FROM cases ORDER BY rowid')],ROWS)
            finally:
                db.close()
    def test_labels(self):
        self.assertEqual(d.compare_observations(ROWS,OBS)['matching_pairs'],114)
        partial=d.compare_observations(ROWS,OBS[:-1])
        self.assertEqual((partial['matching_pairs'],partial['missing_endpoints']),(113,1))
        for outcome in ('output_changed','timeout','dependency_blocked','build_or_run_blocked'):
            changed=[dict(OBS[0],observed='0'*64,outcome=outcome)]+OBS[1:]
            report=d.compare_observations(ROWS,changed)
            self.assertEqual((report['matching_pairs'],report['reported_pairs']),(113,114))
            self.assertIsNone(report['repair_rate'])
    def test_conflicts(self):
        for field in ('a_id','archive','selected','client','observed','environment','pair_proof','lock'):
            changed=[dict(OBS[0],**{field:'0'*64})]+OBS[1:]
            with self.assertRaises(ValueError):
                d.compare_observations(ROWS,changed)
        with self.assertRaises(ValueError):
            d.compare_observations(ROWS,OBS+[OBS[-1]])
        with self.assertRaises(ValueError):
            d.compare_observations(ROWS,[dict(OBS[0],receipt=OBS[1]['receipt'])]+OBS[1:])
    def test_package_drift(self):
        files={k:d.get_bytes(RELEASE/k) for k in d.FILES}
        for k in ('status.zh.csv','endpoints.csv','hold.csv','internal_technical.csv','history.csv','attempts.csv'):
            v=files[k].splitlines(keepends=True)
            with self.assertRaises(ValueError):
                d.validate_files(dict(files,**{k:b''.join(v[:-1])}))
        with self.assertRaises(ValueError):
            d.validate_files({key:value for key,value in files.items() if key!='feedback.csv'})
    def test_mislabeled(self):
        item=copy.deepcopy(ROWS[0])
        item['normal']['endpoints']['old']['observed']='0'*64
        item['frozen_sha256']=d.fixed(item)
        with self.assertRaises(ValueError):
            d.validate_row(item)
        item=copy.deepcopy(ROWS[0])
        item['normal']['eligible']=False
        item['frozen_sha256']=d.fixed(item)
        with self.assertRaises(ValueError):
            d.validate_row(item)
    def test_controls_not_interchangeable(self):
        row=copy.deepcopy(ROWS[0])
        row['normal']['client']=ROWS[1]['normal']['client']
        row['frozen_sha256']=d.fixed(row)
        with self.assertRaises(ValueError):
            d.parse(d.jsonl([row]+ROWS[1:]))
    def test_incident_scope(self):
        with tempfile.TemporaryDirectory()as t:
            f=Path(t)/'incidents.jsonl'
            event,_=feedback.write(ROWS,f,REF,'A-078','exposure')
            active,state=d.active_rows(ledger=f)
            self.assertEqual(state['suspended'],['A-061','A-078','A-094'])
            self.assertEqual(d.summarise(active)['internal_technical'],3)
            with self.assertRaises(ValueError):
                d.compare_observations(active,OBS)
            feedback.write(ROWS,f,REF,resolve=event['id'])
            self.assertEqual(d.active_rows(ledger=f)[0],ROWS)
    def test_wrong_pointer(self):
        with tempfile.TemporaryDirectory()as t:
            folder=Path(t)
            obj=json.loads((ROOT/'CURRENT.json').read_text())
            obj['version']='../elsewhere'
            (folder/'CURRENT.json').write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                d.open_release(folder)

if __name__=='__main__':
    unittest.main()
