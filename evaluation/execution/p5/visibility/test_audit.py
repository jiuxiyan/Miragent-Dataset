"""Synthetic scanner fixtures only."""
import unittest
from audit import mask, TEST, module_spans, url_kind, screen_file

CASE={'a_id':'fixture', 'reference_endpoint':'9.8.7','fix_commits':[],'version':'1.0.0'}


class Screening(unittest.TestCase):
    def test_independent_roles(self):
        self.assertEqual(url_kind('https://www.apache.org/licenses/fixture'), 'license_links')
        self.assertEqual(url_kind('https://code.invalid/org/repo/pull/123'), 'focused_links')
        self.assertEqual(url_kind('https://docs.rs/example/'), 'documentation_links')
        self.assertEqual(url_kind('https://example.invalid/security/intro'), 'other_links')

    def test_ignore_markers_in_strings_comments_and_nested_comments(self):
        s='/* /* #[test] */  */\n// #[test]\nlet x = r#"#[test]"#;\n#[test]'
        code=mask(s)
        self.assertEqual(len(code),len(s))
        self.assertEqual(code.count('\n'),s.count('\n'))
        self.assertEqual(len(TEST.findall(code)),1)

    def test_only_locate_confirmed_test_modules(self):
        s='#[cfg(test)]\n#[allow(dead_code)] mod x { let s="}"; #[test] fn f() {} }\n#[test]'
        spans=module_spans(mask(s))
        self.assertEqual(spans,[(0,s.index('\n#[test]'))])
        row=screen_file(CASE,1,'fixture',s.encode())
        self.assertEqual(row['test_attrs'],2)
        self.assertEqual(row['test_attrs_outside_detected_modules'],1)
        self.assertEqual(row['release'],'held_for_review')

    def test_no_copy_or_release(self):
        for data in (b'// fix a soundness issue',b'// v 9.8.7',b'include!(target);',b'',b'// no links'):
            x=screen_file(CASE,1,'fixture',data)
            self.assertEqual(x['release'],'held_for_review')
            self.assertNotIn('fixture',str({k:v for k,v in x.items() if k!='a_id'}))
            if data:
                self.assertNotIn(data.decode(),str(x))


if __name__=='__main__':
    unittest.main()
