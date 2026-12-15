"""Admission cross-table checks. Mutations use a copy loaded for each assertion."""
import unittest
from unittest.mock import patch
import combine as c


class Combining(unittest.TestCase):
    def test_published_tables(self):
        c.compare(c.produce())

    def reject(self,table,field,value):
        def load(path):
            import common
            rows=common.load(path)
            if path==c.HERE/table:rows[0][field]=value
            return rows
        with patch.object(c,"load",load),self.assertRaises(ValueError):c.inventory()

    def test_changed_owner(self):
        self.reject("behavior/new_scenarios.csv","a_id","A-009")

    def test_miscast_role(self):
        self.reject("coverage/new_scenarios.csv","role","target")

    def test_foreign_file(self):
        self.reject("behavior/new_scenarios.csv","evidence","elsewhere.csv")

    def test_duplicate_id(self):
        sid=next(x["scenario_id"] for x in c.load(c.OLD/"scenarios.csv") if x["a_id"]=="A-092")
        self.reject("coverage/new_scenarios.csv","scenario_id",sid)

    def test_changed_track(self):
        rows=c.keyed(c.OLD/"tasks.csv")
        rows["A-078"]["track"]="runtime"
        with self.assertRaises(ValueError):c.index(rows)


if __name__=="__main__":unittest.main()
