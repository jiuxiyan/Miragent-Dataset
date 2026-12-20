"""Only in-memory metadata mutations. No compiler or stored program execution."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit
from binding import transition


class Verification(unittest.TestCase):
    def setUp(self):
        self.archive,self.runs=audit.read()

    def rejected(self):
        with self.assertRaises(ValueError):
            audit.verify(self.archive,self.runs)

    def mutate(self,**kw):
        for r in self.runs:r["rows"][0].update(**kw)
        self.rejected()

    def test_complete(self):
        audit.verify(self.archive,self.runs)

    def test_missing_archive_row(self):
        self.archive.pop()
        self.rejected()

    def test_duplicate_round(self):
        self.archive[1]["round"]=self.archive[0]["round"]
        self.rejected()

    def test_lost_optin(self):
        next(r for r in self.archive if r["role"]=="optin")["role"]="target"
        self.rejected()

    def test_wrong_archive_graph(self):
        self.archive[0]["resolved_non_client_sha256"]="a"*64
        self.rejected()

    def test_wrong_build_input(self):
        self.mutate(source_tree_sha256="c"*64)

    def test_swap_lock(self):
        self.mutate(lock_sha256=self.runs[0]["rows"][1]["lock_sha256"])

    def test_compiler_trace_drift(self):
        self.mutate(depinfo_sha256="d"*64)

    def test_repeated_failure(self):
        for r in self.runs:r["rows"][0]["phases"][2]["exit"]=1
        self.rejected()

    def test_mismatched_repeat(self):
        self.runs[1]["rows"][0]["matched"]=False
        self.rejected()

    def test_release_manifest(self):
        left={"x":"a","same":"q","removed":"w"}
        right={"x":"b","same":"q","added":"z"}
        self.assertEqual(transition(left,right),[["added",None,"z"],["removed","w",None],["x","a","b"]])
        self.assertNotEqual(transition(left,right),transition(right,left))


if __name__=="__main__":unittest.main()
