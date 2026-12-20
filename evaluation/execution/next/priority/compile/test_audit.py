import unittest
import audit


class RegistryChecks(unittest.TestCase):
    def setUp(self):
        self.rows=audit.locks.rows(audit.HERE/"dependencies.csv")

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            audit.verify(self.rows+self.rows[:1])

    def test_ambiguous(self):
        pkgs=[{"name":"c","version":"1"},{"name":"c","version":"2"}]
        with self.assertRaises(ValueError):
            audit.select("c",pkgs)
        self.assertEqual(audit.select("c 2",pkgs),pkgs[1])

    def test_dependency_distance(self):
        pkgs=[{"name":"x","version":"1","dependencies":["y","z"]},
              {"name":"y","version":"1","dependencies":["z"]},
              {"name":"z","version":"1"}]
        self.assertEqual(audit.trace(pkgs,pkgs[0])[("z","1")],1)

    def test_incorrect_origin(self):
        item=next(r for r in self.rows if r["origin"]=="missing")
        item["origin"]="local_cache"
        with self.assertRaises(ValueError):
            audit.verify(self.rows)

    def test_role_disagreement(self):
        item=next(r for r in self.rows if r["relation"]=="common")
        item["relation"]="old_only"
        with self.assertRaises(ValueError):
            audit.verify(self.rows)


if __name__=="__main__":
    unittest.main()
