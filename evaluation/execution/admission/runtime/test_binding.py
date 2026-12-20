"""Offline checks of the redacted report and inert toy inventories."""
import json
import tempfile
from pathlib import Path
import unittest

from binding import HERE, apply_in_memory, pin, release_delta, patch_digest, compiler_inputs
from audit import verify


class BindingChecks(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads((HERE/'receipts.json').read_bytes())
        self.overlay=next(x for x in self.doc["rows"] if x["arm"]=="maintenance")

    def rejects(self,mutate):
        mutate(self.overlay)
        self.overlay["receipt_sha256"]=pin({k:v for k,v in self.overlay.items() if k!="receipt_sha256"})
        with self.assertRaises(ValueError): verify(self.doc)

    def test_snapshot(self):
        self.assertEqual(verify(self.doc),(HERE/'cases.csv').read_bytes())

    def test_omitted_row(self):
        self.doc["rows"].pop()
        with self.assertRaises(ValueError):verify(self.doc)

    def test_wrong_profile(self):
        self.rejects(lambda r:r.update(profile="release"))

    def test_wrong_archive(self):
        self.rejects(lambda r:r.update(archive_sha256=pin("wrong release")))

    def test_wrong_patch(self):
        self.rejects(lambda r:r.update(patch_sha256=pin("other change")))

    def test_reference_substitution(self):
        self.rejects(lambda r:r.update(initial_tree_sha256=r['compiled_tree_sha256']))

    def test_wrong_source(self):
        self.rejects(lambda r:r.update(compiled_tree_sha256=r['initial_tree_sha256']))

    def test_wrong_client(self):
        self.rejects(lambda r:r.update(client_sha256=pin("another test")))

    def test_graph_substitution(self):
        self.rejects(lambda r:r.update(dependency_graph_sha256=pin("wrong graph")))

    def test_miri_input_mismatch(self):
        self.rejects(lambda r:r.update(miri_inputs_sha256=pin("changed inputs")))

    def test_wrong_output(self):
        self.rejects(lambda r:r["stages"][-1].update(process_sha256=pin("changed output")))

    def test_approval_without_signoff(self):
        self.doc["admissions"]=1
        with self.assertRaises(ValueError):verify(self.doc)

    def test_inert_realization(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()
            old,new=(root/"old",root/"new")
            for tree,name in ((old,"before"),(new,"after")):
                (tree/'src').mkdir(parents=True)
                (tree/"Cargo.toml").write_text("inert")
                (tree/"src/lib.rs").write_text(name)
                (tree/name).write_text("illustration")
            a,b,ops=release_delta(old,new)
            self.assertEqual(len(ops),3)
            self.assertNotEqual(patch_digest(ops),patch_digest(ops[:-1]))
            with self.assertRaises(ValueError):apply_in_memory(old,a,b,[("unlisted",None,b"absent")])
            apply_in_memory(old,a,b,ops)
            with self.assertRaises(ValueError):apply_in_memory(old,a,b,ops)

    def test_unknown_compiler_input(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve()
            f=root/'client/target/toy-1.d'
            f.parent.mkdir(parents=True)
            other=root/'alternate'
            other.write_bytes(b"not a workspace file")
            f.write_text('meta.rmeta: '+str(other))
            with self.assertRaisesRegex(ValueError,"foreign compiler input"):
                compiler_inputs(root/'client','toy',{},False)


if __name__=="__main__":
    unittest.main()
