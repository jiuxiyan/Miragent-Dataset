"""Small in-memory negative checks. No access to private volumes required."""
from pathlib import Path
import io
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit


class Check(unittest.TestCase):
    def test_outer_member_bounds(self):
        storage=io.BytesIO()
        with zipfile.ZipFile(storage,'w') as z:
            z.writestr('first',b'1')
            z.writestr('second',b'222')
        with zipfile.ZipFile(storage) as z:
            row=dict(delivery_member='first',file_size=1,sha256=audit.digest(b'1'))
            w=audit.window(z,row)
            self.assertEqual(w.read(100),b'1')
            self.assertEqual(w.read(),b'')
            with self.assertRaises(OSError):w.seek(2)
            row['sha256']=audit.digest(b'2')
            with self.assertRaises(ValueError):audit.window(z,row)

    def test_identity_requires_package_proof(self):
        ep={'id':dict(case_id='case',version='one',crate='example',source_sha256='old')}
        files={'a/item.json':dict(identity='case',version='one',crate='example',hash='one'),
               'a/item.rs':dict(hash='two'),'b/item.crate':dict(hash='old')}
        with self.assertRaises(ValueError):audit.validate_package(files,ep,'id')
        files['a/item.crate']=files.pop('b/item.crate')
        self.assertEqual(audit.validate_package(files,ep,'id')[1]['.crate'],'old')
        files['a/item.json']['identity']='another'
        with self.assertRaises(ValueError):audit.validate_package(files,ep,'id')

    def test_prefix_exact_raw_bytes(self):
        b=b'a\nb\n'
        args=(audit.digest(b),'A-041',['A-039','A-040'],115)
        self.assertTrue(audit.check_prefix(b,*args))
        self.assertFalse(audit.check_prefix(b'a\r\nb\r\n',*args))
        with self.assertRaises(ValueError):
            audit.check_prefix(b,args[0],args[1],['A-040','A-039'],115)

    def test_streams_are_local(self):
        step=dict(stderr_bytes=0,stderr_sha256=audit.EMPTY,stdout_bytes=1,stdout_sha256=audit.digest(b'1'))
        rows={'r/s/result.json':('metadata',1,step),
              'r/s/stderr':(audit.EMPTY,0,None),
              'q/s/stdout':(audit.digest(b'1'),1,None)}
        with self.assertRaises(ValueError):audit.pair_outputs(step,'r',rows)
        rows['r/s/stdout']=rows.pop('q/s/stdout')
        self.assertEqual(audit.pair_outputs(step,'r',rows),1)
        rows['r/s/stderr']=(audit.EMPTY,1,None)
        with self.assertRaises(ValueError):audit.pair_outputs(step,'r',rows)

    def test_control_result_cannot_be_promoted(self):
        d=audit.data()
        self.assertEqual(audit.static_control(d)['decision'],'hold')
        old=audit.by_id(d['held.json']['individual_runs'],'side')['old']
        old['phases'][-1]['exit_code']=0
        with self.assertRaises(ValueError):audit.static_control(d)

    def test_different_metadata_scope(self):
        d=audit.data()
        r=next(x for x in d['views.csv'] if x['a_id']=='A-089' and x['manifest_evidence']=='suffix_equal')
        r['manifest_evidence']='path_equal'
        with self.assertRaises(ValueError):audit.static_control(d)

    def test_changed_output_pins(self):
        with self.assertRaises(ValueError):
            audit.checked(audit.HERE/'snapshot.json',audit.EMPTY)


if __name__=='__main__':
    unittest.main()
