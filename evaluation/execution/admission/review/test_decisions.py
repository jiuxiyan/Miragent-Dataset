"""Isolated, in-memory review examples. Nothing here is taken as an actual decision."""
import copy
import unittest
from engine import bind, resolve, registry, projection, configuration
from common import fingerprint as h, SIX, VERSION, OLD, load
from crosscheck import verify


def examples():
    tasks=[]; scenes=[]
    for n in range(1,7):
        track="compile" if n==6 else "runtime"
        i="DEMO"+str(n)
        tasks.append(dict(a_id=i,case_id="example"+str(n),track=track,isolation_group="DEMO1" if n==2 else i,
                          source_sha256=h([i,0]),reference_sha256=h([i,1]),decision="hold"))
        for role in ("compile_target" if track=="compile" else "target","legal_control","private_regression"):
            scenes.append(dict(a_id=i,scenario_id=i+"-"+role,role=role,origin="test",scoring="no"))
    roster,by=registry(tasks,scenes,"demo")
    signed=[]
    for n,vote in [(1,"admit"),(2,"merge"),(4,"development"),(5,"exclude"),(6,"admit")]:
        i="DEMO"+str(n)
        digest=lambda k:h([i,k])
        t=roster[i]
        r=dict(**bind(t,by[i],"demo"),decision=vote,reviewer_digest=digest("signer"),signed_off=True,
               decision_digest=digest("decision"),reason_digest=digest("basis"),method_tuning="unused")
        if vote in {"admit","merge"}:
            owner="DEMO1" if n==2 else i
            r.update(objective_sha256=h(owner),task_id=owner,members=["DEMO1","DEMO2"] if n<3 else [i],
                     group_cleared=True,requirements={s:{} for s in by[i]},profiles={},
                     gates={g:{"pass":True,"sha256":digest(g)} for g in SIX})
            for cfg in ("debug","release"):
                b=dict(tree=digest([cfg,"tree"]),patch=digest("patch"),graph=digest([cfg,"dependency"]))
                technical=digest([cfg,"technical"])
                p=dict(configuration=cfg,effective=dict(profile=cfg,features=[],default_features=False),validated=True,environment_sha256=h(cfg),technical_sha256=technical,
                       binding=dict(**b,compiled_tree=b["tree"],receipt_patch=b["patch"]),observations={})
                for sid in by[i]:
                    contract=digest([cfg,sid])
                    r["requirements"][sid][cfg]=contract
                    x=dict(**b,a_id=i,scenario_id=sid,configuration=cfg,technical_sha256=technical,contract_sha256=contract)
                    for side,field in [("old","source_sha256"),("reference","reference_sha256")]:
                        x[side]=dict(side=side,verified=True,infrastructure_failure=False,
                            environment_sha256=h(cfg),archive_sha256=t[field],receipt_sha256=digest([sid,cfg,side]),evidence_sha256=digest(["source",sid,cfg,side]))
                    p["observations"][sid]=x
                r["profiles"][cfg]=p
        r["projection_sha256"]=projection(r)
        signed.append(r)
    return tasks,scenes,signed


class Tests(unittest.TestCase):
    def setUp(self):
        self.t,self.s,self.r=examples()
        self.result=resolve(self.t,self.s,self.r,"demo")
        self.first=self.r[0]
        self.p=self.first["profiles"]["debug"]
        self.obs=next(iter(self.p["observations"].values()))

    def reject(self,refresh=True):
        if refresh:
            for r in self.r:r["projection_sha256"]=projection(r)
        with self.assertRaises(ValueError):
            resolve(self.t,self.s,self.r,"demo")
        with self.assertRaises(ValueError):
            verify(self.t,self.s,self.r,self.result,"demo")

    def test_mixed(self):
        x=verify(self.t,self.s,self.r,self.result,"demo")
        self.assertEqual(x["decisions"],dict(admit=2,merge=1,hold=1,development=1,exclude=1))
        self.assertEqual((x["scored_tasks"],x["scoring_scenarios"],x["required_configured_pairs"]),(2,9,18))

    def test_real_empty(self):
        t,s=load(OLD/"tasks.csv"),load(OLD/"scenarios.csv")
        result=resolve(t,s,[])
        self.assertEqual(verify(t,s,[],result,VERSION)["decisions"],{"hold":120})

    def test_no_mixed_synthetic(self):
        with self.assertRaises(ValueError):resolve(self.t,self.s,self.r,VERSION)

    def test_review_lost(self):
        self.first["signed_off"]=False
        self.reject()

    def test_scope_changed(self):
        self.s[0]["origin"]="changed"
        self.reject()

    def test_wrong_tree(self):
        self.p["binding"]["compiled_tree"]=h("other")
        self.reject()

    def test_wrong_patch(self):
        self.obs["patch"]=h("not consumed")
        self.reject()

    def test_wrong_case(self):
        self.obs["a_id"]="DEMO2"
        self.reject()

    def test_wrong_version(self):
        self.first["version"]="other"
        self.reject()

    def test_unsigned_peer(self):
        self.r[1]["method_tuning"]="unknown"
        self.reject()

    def test_infrastructure(self):
        self.obs["old"]["infrastructure_failure"]=True
        self.reject()

    def test_omitted_configuration(self):
        del self.first["profiles"]["release"]
        self.reject()

    def test_pooled_configuration(self):
        q=self.first["profiles"]["release"]
        q["environment_sha256"]=h("debug")
        for x in q["observations"].values():
            for side in ("old","reference"):x[side]["environment_sha256"]=h("debug")
        self.reject()

    def test_wrong_contract(self):
        self.obs["contract_sha256"]=h("changed")
        self.reject()

    def test_missing_control(self):
        sid="DEMO1-private_regression"
        del self.p["observations"][sid]
        del self.first["requirements"][sid]["debug"]
        self.reject()

    def test_merged_different_task(self):
        self.r[1]["objective_sha256"]=h("different")
        self.reject()

    def test_reused_receipt(self):
        self.obs["old"]["receipt_sha256"]=self.obs["reference"]["receipt_sha256"]
        self.reject()

    def test_unapproved_gate(self):
        for g in SIX:
            self.first["gates"][g]["pass"]=False
            self.reject()
            self.first["gates"][g]["pass"]=True

    def test_conflict(self):
        self.r.append(dict(self.first,decision="exclude"))
        self.reject()

    def test_signed_projection(self):
        self.first["reason_digest"]=h("changed")
        self.reject(False)

    def test_paired_deletion(self):
        del self.first["profiles"]["debug"]
        for per in self.first["requirements"].values():del per["debug"]
        self.reject(False)

    def test_wrong_profile_in_label(self):
        self.p["effective"]["profile"]="release"
        self.reject()

    def test_inconsistent_patch(self):
        self.p["binding"]["patch"]=self.p["binding"]["receipt_patch"]=h("different")
        for r in self.p["observations"].values():r["patch"]=h("different")
        self.reject()

    def test_compile_scope(self):
        for i,features in [("A-119",["other"]),("A-075",[])]:
            with self.assertRaises(ValueError):
                configuration(i,"baseline",dict(profile="dev",features=features,default_features=False))
        configuration("A-119","baseline",dict(profile="dev",features=[],default_features=False))
        configuration("A-075","baseline",dict(profile="dev",features=["std"],default_features=False))

    def test_actual_scope_loss(self):
        t,s=load(OLD/"tasks.csv"),load(OLD/"scenarios.csv")
        s.pop()
        with self.assertRaises(ValueError):resolve(t,s,[])

    def test_swapped_identity_projection(self):
        self.first["reviewer_digest"]=h("different")
        self.reject(False)

    def test_recycled_original(self):
        self.obs["old"]["evidence_sha256"]=self.obs["reference"]["evidence_sha256"]
        self.reject()

    def test_score_changes(self):
        for n,k in [(0,"decision"),(1,"scoring"),(2,"members")]:
            out=copy.deepcopy(self.result)
            out[n][0][k]="tamper"
            with self.assertRaises(ValueError):verify(self.t,self.s,self.r,out,"demo")


if __name__=="__main__":
    unittest.main()

