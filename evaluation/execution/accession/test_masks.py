"""Private syntax test fixtures are small, inert text fragments; they are never expanded or executed."""
import unittest
from review_masks import attribute_gate, macro_document, macro_test, guarded, source_redirect, metadata, PARSER, nodes

def locate(text,fn):
    raw=text.encode()
    tree=PARSER.parse(raw).root_node
    return [item for v in nodes(tree) if (item:=fn(v))]

class TestMasks(unittest.TestCase):
    def test_no_mixed_document_and_build_attribute(self):
        self.assertFalse(locate('#[cfg_attr(x, doc="note", inline)] fn f(){}',metadata))
        self.assertTrue(locate('#[cfg_attr(x, doc="note")] fn f(){}',metadata))
    def test_do_not_change_deprecation_version(self):
        self.assertFalse(locate('#[deprecated(since="0.1",note="https://example.org")]fn f(){}',metadata))
        self.assertEqual(locate('#[deprecated(note="https://example.org")]fn f(){}',metadata)[0][1],'deprecation_note')
    def test_comments_are_not_includes(self):
        self.assertFalse(source_redirect(b'// test.rs\nfn f(){}','test.rs'))
        self.assertTrue(source_redirect(b'const T:&str="test.rs";','test.rs'))
    def test_module_gate(self):
        ok='#[cfg(all(test, not(target_arch = "wasm32")))]mod tests;'
        self.assertTrue(locate(ok,attribute_gate))
        for item in ('not(test)','any(test, unix)','unix','all(unix, not(test))'):
            self.assertFalse(locate('#[cfg('+item+')]mod tests;',attribute_gate))
    def test_macro_definition_only(self):
        self.assertFalse(locate('item!(#[doc="text"] fn f(){});',macro_document))
        self.assertFalse(locate('macro_rules! m {(#[doc=$doc:tt])=>{}}',macro_document))
        self.assertTrue(locate('macro_rules! m {()=>{#[doc="text"]fn f(){}}}',macro_document))
    def test_gated_module_in_macro(self):
        m='macro_rules! m {()=>{#[cfg(test)]mod checks {} fn f(){}}}'
        interval,action=locate(m,macro_test)[0]
        self.assertEqual(m[slice(*interval)],'#[cfg(test)]mod checks {}')
        self.assertFalse(locate(m.replace('cfg(test)','cfg(not(test))'),macro_test))
    def test_field_exclusion(self):
        f='struct S { #[cfg(test)] extra: bool, kept: u8 }'
        span,kind=locate(f,guarded)[0]
        self.assertEqual(f[slice(*span)],'#[cfg(test)] extra: bool,')
        self.assertFalse(locate(f.replace('cfg(test)','cfg(unix)'),guarded))
    def test_no_runtime_statement_removal(self):
        self.assertFalse(locate('fn f(){ #[cfg(not(test))] let x=5; }',guarded))
        self.assertFalse(locate('fn f(){ let x=1; }',guarded))

if __name__=='__main__':unittest.main()
