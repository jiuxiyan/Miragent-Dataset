"""Build transient table shapes in memory and check rejection conditions."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("check_second_snapshot",Path(__file__).with_name("verify.py"))
v=importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class TestEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files=v.Files()
        cls.cases,cls.old,ep,cls.groups=v.inventory(files)
        cls.source,cls.counts,cls.pairs,_=v.registered(files,ep)
        cls.states=v.derive_status(files,cls.old)

    def setUp(self):
        self.tasks={i:dict(r,status=self.states[i],known_scenarios=str(self.counts[i]),
                           has_legal_pair=str(int(i in self.pairs)),task_id="") for i,r in self.old.items()}
        self.scenarios={s:dict(r,task_id="") for s,r in self.source.items()}
        self.held={i:dict(reason="synthetic",next_step="review") for i in self.tasks}
        self.gates={i:dict(g1_scope="draft",g2_visibility="draft",g3_pair="draft",g4_behavior="draft",
                           g5_binding="draft",g6_approval="none",decision="hold") for i in self.tasks}

    def check(self):
        v.check_tables(self.tasks,self.scenarios,self.held,self.gates,
                       self.old,self.source,self.counts,self.pairs,self.states)

    def test_inventory(self):
        self.check()
        self.assertEqual((len(self.source),len(self.counts),len(self.pairs)),(73,26,23))
        self.assertEqual(len(set(self.groups.values())),109)

    def test_hide_disagreement(self):
        self.scenarios[v.HELD]["observations"]="matched"
        with self.assertRaises(ValueError):self.check()

    def test_erase_earlier_pair(self):
        self.tasks["A-036"]["has_legal_pair"]="0"
        with self.assertRaises(ValueError):self.check()

    def test_false_task_assignment(self):
        self.scenarios["A-075-P52-01"]["task_id"]="not-authorized"
        with self.assertRaises(ValueError):self.check()

    def test_swap_groups(self):
        self.tasks["A-118"]["isolation_group"]="A-118"
        with self.assertRaises(ValueError):self.check()

    def test_unbound_approval(self):
        self.gates["A-119"]["g6_approval"]="approved"
        with self.assertRaises(ValueError):self.check()

    def test_stale_status(self):
        self.tasks["A-067"]["status"]="阻塞"
        with self.assertRaises(ValueError):self.check()


if __name__=="__main__":
    unittest.main()
