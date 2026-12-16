"""Local reader, real receipt binding, duplicate, partition, and reversible incident tests."""
import copy, unittest, tempfile, sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import reader, feedback

ROOT=Path(__file__).resolve().parent
PATHS=('P5.68','P5.69/b030','P5.69/b060','P5.70/b090','P5.70/b114')
DATA=b''.join((ROOT/p/'additions.jsonl').read_bytes()for p in PATHS)
SCOPE=reader.digest(DATA)
ROWS=reader.read(DATA)
class Intake(unittest.TestCase):
    def rejection(self,mutate):
        rows=copy.deepcopy(ROWS)
        mutate(rows)
        for r in rows:
            r['row_sha256']=reader.mark(r)
        with self.assertRaises(ValueError):
            reader.read(reader.jsonl(rows))
    def test_roundtrip(self):
        s=reader.consume(DATA)
        self.assertEqual((s['data'],s['groups'],s['loaded_endpoints'],s['internal_technical'],
                          s['independent_approval']),(114,105,228,4,0))
    def test_missing_entry(self):
        self.rejection(lambda a:a[0].update(bound_entries=0))
    def test_shared_entry(self):
        self.rejection(lambda a:a[1].update(entry_set=a[0]['entry_set']))
    def test_shared_receipt(self):
        self.rejection(lambda a:a[1]['endpoints']['reference'].update(receipt=a[0]['endpoints']['reference']['receipt']))
    def test_wrong_version(self):
        self.rejection(lambda a:a[1]['endpoints']['old'].update(archive=a[0]['endpoints']['old']['archive']))
    def test_failed_build_cannot_be_pass(self):
        self.rejection(lambda a:a[3]['endpoints']['old'].update(outcome='check_pass'))
    def test_truncate(self):
        with self.assertRaises(ValueError):
            reader.read(DATA[:-1])
    def test_duplicate_input(self):
        with self.assertRaises(ValueError):
            reader.read(DATA+DATA)
    def test_unsanctioned_approval(self):
        self.rejection(lambda a:a[0].update(independent_approval=True))
    def test_smoke_as_repair(self):
        self.rejection(lambda a:a[5].update(internal_technical=True,scoring_checks=3,score_basis='0'*64))
    def test_group(self):
        self.rejection(lambda a:a[3].update(group_members=['A-078'],isolation_group='A-078'))
    def test_rollback(self):
        with tempfile.TemporaryDirectory()as tmp:
            f=Path(tmp)/'example.jsonl'
            def report(*args,**kw):
                return feedback.write(ROWS,f,SCOPE,*args,**kw)
            a,state=report('A-078','exposure')
            self.assertEqual((state['active'],state['suspended']),(111,['A-061','A-078','A-094']))
            b,state=report('A-061','receipt_mismatch')
            self.assertEqual(state['active'],111)
            _,state=report(resolve=a['id'])
            self.assertEqual(state['suspended'],['A-061'])
            with self.assertRaises(ValueError):
                report(resolve=a['id'])
            _,state=report(resolve=b['id'])
            usable,_=feedback.active(ROWS,feedback.read_file(f),SCOPE)
            self.assertEqual(reader.jsonl(usable),DATA)
            self.assertEqual(state['events'],4)
    def test_notes_do_not_exclude(self):
        v=feedback.make(ROWS,[],SCOPE,'A-001','behavior_question')
        self.assertEqual(feedback.active(ROWS,[v],SCOPE)[0],ROWS)
    def test_bad_event(self):
        event=feedback.make(ROWS,[],SCOPE,'A-119','source_mismatch')
        with self.assertRaises(ValueError):
            feedback.active(ROWS,[event],'0'*64)
        with self.assertRaises(ValueError):
            feedback.active(ROWS,[dict(event,a_id='A-075')],SCOPE)
        with self.assertRaises(ValueError):
            feedback.make(ROWS,[event],SCOPE,'A-119','source_mismatch')
        with self.assertRaises(ValueError):
            feedback.make(ROWS,[],SCOPE,'A-002','source_mismatch')
    def test_concurrent(self):
        with tempfile.TemporaryDirectory()as tmp,ThreadPoolExecutor(max_workers=4)as pool:
            f=Path(tmp)/'local.jsonl'
            list(pool.map(lambda r:feedback.write(ROWS,f,SCOPE,r['a_id'],'wrong_pair'),ROWS[:8]))
            events=feedback.read_file(f)
            self.assertEqual(len(feedback.active(ROWS,events,SCOPE)[0]),106)
            with self.assertRaises(ValueError):
                feedback.active(ROWS,events[1:],SCOPE)
            f.write_bytes(f.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                feedback.read_file(f)

if __name__=='__main__':
    unittest.main()
