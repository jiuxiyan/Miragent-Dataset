"""Synthetic identifiers only. Test decisions are never serialized to the review store."""
import unittest
from copy import deepcopy
from policy import GATES,identity,index_catalog,materialize,obj_hash,VERSION,catalog,load,HERE
from verify import verify


def demo():
    rows=[]; scenes=[]
    for i in range(1,7):
        name="DEMO"+str(i)
        track="compile" if i==6 else "runtime"
        rows.append(dict(a_id=name,case_id="demo-case-"+str(i),track=track,
            isolation_group="DEMO1" if i==2 else name,source_sha256=obj_hash([i,"old"]),
            reference_sha256=obj_hash([i,"ref"]),decision="hold"))
        for role in (("target" if track=="runtime" else "compile_target"),"legal_control","private_regression"):
            scenes.append(dict(a_id=name,scenario_id=name+"-"+role,role=role,scoring="no"))
    tasks,by=index_catalog(rows,scenes)
    decisions=[]
    for k,action in [(1,"admit"),(2,"merge"),(4,"exclude"),(5,"development"),(6,"admit")]:
        i="DEMO"+str(k)
        root="DEMO1" if k==2 else i
        h=lambda s:obj_hash([i,s])
        v=dict(**identity(tasks[i],by[i],"demo"),decision=action,signed_off=True,
               method_tuning="unused",reviewer_digest=h("reviewer"),record_digest=h("record"),
               reason_digest=h("reason"))
        if action in {"admit","merge"}:
            binding=dict(tree=h("tree"),compiled_tree=h("tree"),patch=h("p"),receipt_patch=h("p"),dependency_graph=h("g"))
            obs={s:dict(scenario_id=s,environment=h("env"),reference_environment=h("env"),tree=h("tree"),
                   patch=h("p"),dependency_graph=h("g"),contract_verified=True,old_receipt=h([s,"old"]),
                   reference_receipt=h([s,"reference"])) for s in by[i]}
            v.update(group_cleared=True,technical_review_valid=True,required=sorted(obs),observations=obs,
                     task_id=root,members=["DEMO1","DEMO2"] if root=="DEMO1" else [root],
                     binding=binding,objective_digest=obj_hash(root),
                     gates={g:{"pass":True,"sha256":h(g)} for g in GATES})
        decisions.append(v)
    return rows,scenes,decisions


class TestPolicy(unittest.TestCase):
    def setUp(self):
        self.data=demo()
        self.first=self.data[2][0]

    def reject(self):
        with self.assertRaises(ValueError):
            materialize(*self.data,version="demo")

    def test_mixed(self):
        outputs=materialize(*self.data,version="demo")
        counts=verify(*self.data,*outputs,"demo")
        self.assertEqual(counts["decisions"],dict(admit=2,merge=1,hold=1,exclude=1,development=1))
        self.assertEqual(counts["approved_objectives"],2)
        self.assertEqual(counts["scoring_scenarios"],9)

    def test_real_initial_ledger(self):
        t,s=catalog()
        r=load(HERE/"initial.json")
        self.assertEqual(r["catalog_sha256"],obj_hash([t,s]))
        self.assertEqual(r["indexed_cases"],len(t))
        out=materialize(t,s,r["records"])
        self.assertEqual(verify(t,s,r["records"],*out,VERSION)["decisions"],{"hold":120})

    def test_foreign_case(self):
        self.first["case_id"]="demo-case-2"
        self.reject()

    def test_changed_version(self):
        self.first["version"]="older"
        self.reject()

    def test_required(self):
        self.first["required"].pop()
        self.reject()

    def test_copy_control(self):
        v=list(self.first["observations"].values())
        v[0]["old_receipt"]=v[1]["reference_receipt"]
        self.reject()

    def test_approval(self):
        self.first["signed_off"]=False
        self.reject()

    def test_all_gates(self):
        for key in GATES:
            with self.subTest(key=key):
                self.first["gates"][key]["pass"]=False
                self.reject()
                self.first["gates"][key]["pass"]=True

    def test_changed_catalog(self):
        self.data[1][0]["origin"]="wrong"
        self.reject()

    def test_development_conflict(self):
        self.data[0][4]["isolation_group"]="DEMO1"
        self.data[2][3]["isolation_group"]="DEMO1"
        self.reject()

    def test_conflicting_reviews(self):
        self.data[2].append(dict(self.first,decision="hold"))
        self.reject()

    def test_duplicate_objective(self):
        self.data[2][-1]["objective_digest"]=self.first["objective_digest"]
        self.reject()

    def test_wrong_group(self):
        self.data[0][1]["isolation_group"]="DEMO2"
        self.data[2][1]["isolation_group"]="DEMO2"
        self.reject()

    def test_unknown_tuning(self):
        self.first["method_tuning"]="unknown"
        self.reject()

    def test_bound_tree(self):
        self.first["binding"]["compiled_tree"]=obj_hash("mismatch")
        self.reject()

    def test_bound_patch(self):
        self.first["binding"]["patch"]=obj_hash("mismatch")
        self.reject()

    def test_target_removal(self):
        i=self.first["required"][-1]
        del self.first["observations"][i]
        self.first["required"].remove(i)
        self.reject()

    def test_unmatched_config(self):
        next(iter(self.first["observations"].values()))["environment"]=obj_hash("other")
        self.reject()

    def test_independent_checker(self):
        tables=materialize(*self.data,version="demo")
        for n,field in [(0,"decision"),(1,"scoring"),(2,"members")]:
            copy=deepcopy(tables)
            copy[n][0][field]="changed"
            with self.assertRaises(ValueError):
                verify(*self.data,*copy,"demo")


if __name__=="__main__":
    unittest.main()
