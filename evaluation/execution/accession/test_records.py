"""Small non-program text fixtures for byte alignment and admissions accounting."""
import unittest
from release_compare import identical_outside,lines,NO_EOL
from status import coverage

class Alignment(unittest.TestCase):
    def same(self,x,y,delta):return identical_outside(x,y,lines(delta))
    first=b'@@ -1 +1 @@\n-red\n+blue\n'
    def test_single(self):
        self.assertTrue(self.same(b'red\n',b'blue\n',self.first))
    def test_zero_count(self):
        self.assertTrue(self.same(b'last\n',b'top\nlast\n',b'@@ -0,0 +1 @@\n+top\n'))
        self.assertTrue(self.same(b'red\nlast\n',b'last\n',b'@@ -1 +0,0 @@\n-red\n'))
    def test_context(self):
        self.assertTrue(self.same(b'a\nred\nb\n',b'a\nblue\nb\n',b'@@ -1,3 +1,3 @@\n a\n-red\n+blue\n b\n'))
    def test_two_parts(self):
        both=self.first+b'@@ -3 +3 @@\n-high\n+low\n'
        self.assertTrue(self.same(b'red\na\nhigh\n',b'blue\na\nlow\n',both))
        self.assertFalse(self.same(b'red\na\nhigh\n',b'blue\nb\nlow\n',both))
    def test_line_ending(self):
        mark=NO_EOL+b'\n'
        self.assertTrue(self.same(b'red',b'blue',b'@@ -1 +1 @@\n-red\n'+mark+b'+blue\n'+mark))
        self.assertFalse(self.same(b'red',b'blue',self.first))
        self.assertFalse(self.same(b'red\r\n',b'blue\r\n',self.first))
    def test_fuzzy_positions(self):
        self.assertFalse(self.same(b'x\nred\n',b'x\nblue\n',self.first))
        self.assertFalse(self.same(b'red\n',b'blue\n',b'@@ -01 +0 @@\n-red\n+blue\n'))
    def test_incomplete_or_unparsed(self):
        self.assertFalse(self.same(b'red\n',b'blue\n',b'@@ -1 +1 @@\n-red\n'))
        self.assertFalse(self.same(b'red\n',b'blue\n',self.first+b'\n+unclaimed\n'))
        self.assertFalse(self.same(b'red\n',b'blue\n',self.first+b'-- \n@@ -1 +1 @@\n'))
        self.assertTrue(self.same(b'red\n',b'blue\n',self.first+b'-- \n2.3.1\n'))
    def test_unrecorded_change(self):
        self.assertFalse(self.same(b'red\nend\n',b'blue\nextra\n',self.first))
        self.assertFalse(self.same(b'red\n',b'blue\n',b'Binary files differ\n'+self.first))

class Coverage(unittest.TestCase):
    def test_intersecting_holds(self):
        cases=set(range(120))
        gaps=set(range(6))
        x=coverage(cases,{'in':set(range(50)),'out':set(range(50,61))},gaps)
        self.assertEqual([d['max_total']for d in x],[114]*4)
        self.assertEqual([d['need_with_current_missing']for d in x if d['goal']==114],[44,11])
        self.assertEqual([d['possible_by_count']for d in x],[True,False,True,False])
    def test_unrelated_missing(self):
        with self.assertRaises(ValueError):coverage(set(range(120)),{'group':{1,2}},{124})
if __name__=='__main__':unittest.main()
