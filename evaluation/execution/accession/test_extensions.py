"""Negative boundary tests for internal, source-only extensions."""
import unittest
from supplemental_views import (PARSER,static_routes,pure_doc_binding,documentation_pair,harmless_literal)

def root(s):return PARSER.parse(s).root_node

class Boundaries(unittest.TestCase):
    def test_capture(self):
        s=b'macro_rules! tag { ($(#[doc=$d:tt])*) => { $(#[doc=$d])* struct A; }; }'
        self.assertTrue(pure_doc_binding(root(s)))
        self.assertFalse(pure_doc_binding(root(s.replace(b'doc=$d]',b'doc=$e]'))))
        self.assertFalse(pure_doc_binding(root(s.replace(b'doc=$d]',b'doc="text"]'))))
    def test_pattern_only(self):
        self.assertFalse(pure_doc_binding(root(b'macro_rules! a { ($(#[doc=$d:tt])*)=>{}; }')))
    def test_literal(self):
        self.assertFalse(harmless_literal(root(b'fn x(){log!("#[demo::test]");}')))
        self.assertFalse(harmless_literal(root(b'#[demo::test] fn name() {}')))
    def test_only_doc(self):
        s=(b'#[cfg(doc)] macro_rules! note { {$content:expr,$name:ident} => {#[doc=$content] pub mod $name {}} } '
           b'#[cfg(doc)] mod docs { note!(include_str!("usage.md"),intro); }')
        self.assertEqual(len(documentation_pair(root(s))),2)
        self.assertFalse(documentation_pair(root(s.replace(b'#[cfg(doc)] mod docs',b'mod docs'))))
        self.assertFalse(documentation_pair(root(s.replace(b'mod $name {}',b'mod $name {fn run(){}}'))))
        self.assertFalse(documentation_pair(root(s.replace(b'note!(',b'other!('))))
    def test_cannot_call_through_another_module(self):
        s=b'#[cfg(doc)] macro_rules! a { () => {} } mod x { a!(); }'
        self.assertFalse(documentation_pair(root(s)))
    def test_route(self):
        ok=lambda b:static_routes(b,'tests.rs')
        self.assertTrue(ok(b'#[path="dir/other.rs"] mod other;'))
        for q in (b'#[path="tests.rs"] mod x;',b'#[path="../x.rs"] mod x;',b'#[path="/x.rs"] mod x;',
                b'#[path=concat!("a",".rs")]mod x;',b'include!(file!());',b'include!("demo.rs");',
                b'#[path="other/tests.rs"] mod x;'):
            self.assertFalse(ok(q))
if __name__=='__main__':unittest.main()
