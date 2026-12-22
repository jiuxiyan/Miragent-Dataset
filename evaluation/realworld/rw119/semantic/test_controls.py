"""Offline consistency and rejection tests for the supplementary evidence."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rw119.semantic.controls import transcript


class SemanticControls(unittest.TestCase):
    def test_streams(self):
        good = b'ok\t1\tfirst\nok\t2\tsecond\n'
        rows = transcript(0, good, b'', 2)
        for output in (b'', good[:-1], rows[1], good+rows[0], rows[1]+rows[0], rows[0]*2,
                       b'ok\t1\t\n'+rows[1], b'success\n', good+b'\n'):
            with self.assertRaises(ValueError):
                transcript(0, output, b'', 2)
        for status in (False, -1, 71, 101):
            with self.assertRaises(ValueError):
                transcript(status, good, b'', 2)
        with self.assertRaises(ValueError):
            transcript(0, good, b'unexpected\n', 2)
        bad = b'mismatch\t2\tchanged\n'
        self.assertEqual(transcript(71, rows[0], bad, 2, 2, rows), bad)
        for status, prefix, err in [(0, rows[0], bad), (101, rows[0], bad), (71, b'', bad),
                                    (71, rows[1], bad), (71, rows[0], b'mismatch\t1\tchanged\n'),
                                    (71, rows[0], b'mismatch\t2\tsecond\n'), (71, rows[0], bad*2),
                                    (71, rows[0], b'timeout\n')]:
            with self.assertRaises(ValueError):
                transcript(status, prefix, err, 2, 2, rows)


if __name__ == '__main__':
    unittest.main()
