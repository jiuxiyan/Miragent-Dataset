"""Mutate only in-memory tables. No release, receipt, compiler or network access."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("independent_p5", Path(__file__).with_name("verify.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class Tables:
    def __init__(self, rows):
        self.rows = rows

    def table(self, name, required):
        data = self.rows[name.removeprefix(v.BASE)]
        for r in data:
            v.ensure(set(required) <= set(r), "missing field")
        return data


class IndependentAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = v.Sources()
        cases, ends, routing = v.identities(f)
        links, profiles = v.evidence(f, routing, ends)
        cls.links = links
        expected = v.expected_scenarios(f, profiles)
        cls.boundaries = (cases, ends, routing, expected)
        tasks = []
        for cid, c in sorted(cases.items()):
            tasks.append(dict(a_id=cid, case_id=c["case_id"], track=c["track"], split_group=c["split_group"],
                              source_sha256=c["source_sha256"], reference_sha256=ends[cid]["reference_sha256"],
                              status=routing[cid]["status"], decision="hold"))
        held = [dict(a_id=t["a_id"], reason="test-only", next_step="review") for t in tasks]
        scenarios = [dict(a_id=cid, origin=o, role=r, scenario_id=str(i), scoring="no")
                     for i,(cid,o,r) in enumerate(sorted(expected.elements()))]
        cls.data = {"tasks.csv":tasks, "held.csv":held, "scenarios.csv":scenarios,
                    "scored.csv":[], "excluded.csv":[]}

    def test_consistent_fixture(self):
        summary = v.validate_candidate(Tables(self.data), *self.boundaries)
        self.assertEqual((self.links, summary["known_scenarios"], summary["cases_with_known_scenarios"]),
                         (172, 50, 22))

    def test_identity_and_isolation(self):
        for field, bad in (("a_id","A-002"), ("case_id","other"), ("track","compile"),
                           ("split_group","A-099"), ("source_sha256","0"*64), ("reference_sha256","1"*64),
                           ("status","待复核"), ("decision","admit")):
            changed = deepcopy(self.data)
            changed["tasks.csv"][0][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                v.validate_candidate(Tables(changed), *self.boundaries)

    def test_scenarios(self):
        for field, bad in (("a_id","A-119"), ("origin","unknown"), ("role","wrong"),
                           ("scenario_id",""), ("scoring","yes")):
            changed = deepcopy(self.data)
            changed["scenarios.csv"][0][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                v.validate_candidate(Tables(changed), *self.boundaries)
        changed = deepcopy(self.data)
        rows = changed["scenarios.csv"]
        first = next(r for r in rows if r["origin"] == "p2_history" and r["role"] == "target")
        other = next(r for r in rows if r["a_id"] == first["a_id"] and r["role"] == "target" and r is not first)
        first["scenario_id"] = other["scenario_id"]
        with self.assertRaises(ValueError):
            v.validate_candidate(Tables(changed), *self.boundaries)

    def test_destinations(self):
        for name, change in (("held.csv", lambda rows:rows.pop()),
                             ("held.csv", lambda rows:rows[0].update(reason=" ")),
                             ("held.csv", lambda rows:rows[0].update(next_step="")),
                             ("scored.csv", lambda rows:rows.append({"a_id":"A-001"})),
                             ("excluded.csv", lambda rows:rows.append({"a_id":"A-001"}))):
            changed = deepcopy(self.data)
            change(changed[name])
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.validate_candidate(Tables(changed), *self.boundaries)

    def test_malformed_csv(self):
        for payload in ("", "a_id,a_id\n", "a_id,other\nA-001\n", "a_id\nA-001,extra\n"):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                v.csv_rows(payload, "fixture", ("a_id",))


if __name__ == "__main__":
    unittest.main()
