"""All negative checks use copies in memory, without executing archive code."""
from copy import deepcopy
import unittest

from calibration import compare_pair, verified_pairs
from originals import check_missing


class Calibration(unittest.TestCase):
    def setUp(self):
        self.pairs = list(verified_pairs())

    def test_known_controls(self):
        self.assertEqual(len(self.pairs),12)
        for k,b,a in self.pairs:
            self.assertEqual(compare_pair(k,b,deepcopy(a),a)["task_change_verified"], "no")

    def reject(self, modify):
        for k,b,a in self.pairs:
            c = deepcopy(a)
            modify(c,b)
            with self.subTest(slot=k), self.assertRaises(ValueError):
                compare_pair(k,b,c,a)

    def test_reused_old_tree(self):
        self.reject(lambda c,b:c.update({k:b[k] for k in ("source_tree_sha256","compiled_tree_sha256") if k in b}))

    def test_stale_inputs(self):
        self.reject(lambda c,b:c.update({k:b[k] for k in ("depinfo_sha256","check_inputs_sha256") if k in b}))

    def test_wrong_dependency(self):
        self.reject(lambda c,b:c.update({k:b[k] for k in ("dependency_graph_sha256","graph_sha256") if k in b}))

    def test_client(self):
        self.reject(lambda c,b:c.update(client_sha256="0"*64))

    def test_profile(self):
        self.reject(lambda c,b:c.update(profile="other"))

    def test_scenario(self):
        self.reject(lambda c,b:c.update(scenario_id="other"))

    def test_misbound_change(self):
        self.reject(lambda c,b:c.update({k:"0"*64 for k in ("change_sha256","patch_sha256") if k in c}))

    def test_normal_exit(self):
        def change(c,b):
            if "phases" in c:
                c["phases"][-1]["exit"]=1
            else:
                c["stages"][-1]["exit_code"]=1
        self.reject(change)

    def test_regression_without_exit_failure(self):
        def change(c,b):
            if "phases" in c:
                c["behavior_sha256"]="0"*64
            else:
                c["stages"][-1]["process_sha256"]="0"*64
        self.reject(change)

    def test_new_metadata_requires_review(self):
        job = dict(reused_existing_logs=True,source_sha256="s",stderr_sha256="log",
                   engine="miri-default-stacked-borrows",endpoint="old",exit_code=None,timeout=None)
        with self.assertRaises(ValueError):
            check_missing([job,dict(stderr_sha256="log",exit_code=0,timeout=False)])


if __name__=="__main__":
    unittest.main()
