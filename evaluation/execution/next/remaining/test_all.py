from pathlib import Path
from unittest.mock import patch
import unittest
import consolidate as c


class RemainingTests(unittest.TestCase):
    def test_cross_track_pins(self):
        p=c.missing()
        self.assertEqual(len(p),len(set(x["sha256"] for x in p)))
        self.assertEqual({x["crate"] for x in p if x["tracks"]=="runtime compile"},
                         {"hermit-abi","parking_lot","pin-utils"})

    def test_cross_batch(self):
        rows=c.secondary()
        self.assertEqual(len(rows),99)
        self.assertEqual([x["a_id"] for x in rows if x["prior_status"]!=x["status"]],["A-067"])
        self.assertEqual(len(c.unique(rows)),99)

    def alter(self,name,edit):
        load=c.load
        def changed(p):
            data=load(p)
            if str(p).endswith(name):edit(data)
            return data
        with patch.object(c,"load",side_effect=changed):
            with self.assertRaises(ValueError):
                c.secondary()

    def test_unexpected_release(self):
        self.alter("remaining/visibility.csv",lambda x:x[0].update(release="visible"))

    def test_incomplete_mapping(self):
        self.alter("remaining/groups/usage.csv",lambda x:x.pop())

    def test_missing_view(self):
        self.alter("project-views.csv",lambda x:x.pop(next(j for j,r in enumerate(x) if r["a_id"]=="A-001")))

    def test_duplicate_owner(self):
        self.alter("remaining/coverage/cases.csv",lambda x:x.append(x[0]))

    def test_unknown_archive(self):
        self.alter("data/endpoints.csv",lambda x:x[0].update(source_sha256="0"*64))


if __name__=="__main__":
    unittest.main()
