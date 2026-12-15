"""Public cutoff invariants. Tests modify only copies in memory."""
import csv
from copy import deepcopy
import io
import json
from unittest import TestCase, main
from unittest.mock import patch

import build


class Snapshot(TestCase):
    @classmethod
    def setUpClass(cls):
        result=build.release()
        cls.tables={p.stem:list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
                    for p,b in result.items() if p.suffix=='.csv'}
        cls.summary=json.loads(result[build.OUT/'summary.json'])

    def test_undefined_rates(self):
        for row in [self.summary,*self.summary['tracks'].values()]:
            self.assertIsNone(row['official_denominator'])
            self.assertIsNone(row['repair_rate'])
            self.assertFalse(row['frozen'])

    def test_census(self):
        s=self.summary
        self.assertEqual(s['new_target_case_count'],30)
        self.assertEqual((s['new_scenarios'],s['identified_scenarios']),(51,134))
        self.assertEqual((s['cases_with_scenarios'],s['with_targets']),(46,40))
        self.assertEqual(len(s['with_target_and_matched_controls']),18)
        self.assertEqual(len(self.tables['decisions']),120)
        for name in ('scored','merged','excluded','development'):
            self.assertFalse(self.tables[name])

    def test_profiles(self):
        rows=self.tables['configurations']
        self.assertEqual(len(set(r['scenario_id'] for r in rows)),134)
        self.assertEqual(sum(bool(r['proposed']) for r in rows),23)
        self.assertTrue(all(r['required']==r['scoring']=='no' for r in rows))

    def test_no_relabeling(self):
        tasks,scenes,report,proof,notes=deepcopy(build.acquire())
        scenes[-1]['scoring']='yes'
        with patch.object(build,'acquire',return_value=(tasks,scenes,report,proof,notes)):
            with self.assertRaises(ValueError):
                build.release()

    def test_private_receipt_mismatch(self):
        load=build.load
        def forged(path):
            doc=load(path)
            if path.name=='receipt.json':
                doc['index_set_sha256']='0'*64
            return doc
        with patch.object(build,'load',side_effect=forged):
            with self.assertRaises(ValueError):
                build.release()

    def test_no_signed_defaults(self):
        self.assertTrue(all(t['decision']=='hold' and t['signed']=='no' and not t['task_id']
                            and not t['decision_digest'] for t in self.tables['decisions']))

    def test_batches(self):
        rows=[x for x in self.tables['batches'] if x['track']=='all']
        self.assertEqual((len(rows),sum(int(x['processed']) for x in rows)),(30,120))
        self.assertEqual([(x['cumulative'],x['cumulative_groups'],x['usage_scope']) for x in rows
                          if x['batch'] in ('Q3-4','Q4-2','Q6-2','Q7-13')],
                         [('40','40','44'),('48','47','53'),('70','65','74'),('120','109','120')])


if __name__=='__main__':
    main()
