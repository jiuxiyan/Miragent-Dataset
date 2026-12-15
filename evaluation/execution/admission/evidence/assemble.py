"""Join P5.7 maintenance binding, input review and historical records. No workload execution."""
from pathlib import Path
from collections import Counter
import argparse
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent))
from common import BASE,OLD,PILOTS,load,table,keyed,compare,require


def make():
    src=keyed(OLD/"tasks.csv")
    observations=keyed(BASE/"scope/scenarios.csv","scenario_id")
    visibility=keyed(BASE/"visibility/cases.csv",ids=PILOTS)
    boundary=keyed(BASE/"visibility/boundary.csv",ids=PILOTS)
    previous=keyed(OLD/"gates.csv")
    tracks=keyed(load(BASE/"compile/cases.csv")+load(BASE/"runtime/cases.csv"),ids=PILOTS)
    uses=keyed(BASE/"scope/provenance/usage.csv",ids=PILOTS)
    run=load(BASE/"runtime/receipts.json")
    compile_docs=load(BASE/"compile/bindings.json")
    require(len(compile_docs)==2,"compile rounds")
    comp=compile_docs[0]
    require(comp["model_patch_runs"]==run["method_patch_runs"]==run["target_runs"]==comp["target_runs"]==0,
            "execution scope")
    out=[]
    for i in PILOTS:
        t=src[i]
        track=t["track"]
        is_rt=track=="runtime"
        records=[x for x in (run if is_rt else comp)["rows"] if x["a_id"]==i]
        scenarios={k for k,s in observations.items() if s["a_id"]==i and s["proposed_required"]=="1"
                   and s["role"] in {"legal_control","private_regression"}}
        sides=["old","maintenance","reference"] if is_rt else ["old","reconstructed"]
        cfgs=["dev","release"] if is_rt else [comp["profile"]]
        expected=Counter((j,s,c) for j in scenarios for s in sides for c in cfgs)
        require(len(scenarios)==2 and expected==Counter((x["scenario_id"],x["arm"],x.get("profile",comp["profile"]))
                                                       for x in records),i+" endpoint coverage")
        for x in records:
            require(x["matched"] is True and x["archive_sha256"]==t["source_sha256" if x["arm"]=="old"
                                                                          else "reference_sha256"],i)
        vis,proof=visibility[i],tracks[i]
        require(boundary[i]["model_release"]=="withheld" and uses[i]["method_tuning"]=="unknown" and
                vis["decision"]==proof["decision"]=="hold",i)
        out.append(dict(a_id=i,track=track,maintenance_endpoints=len(records),matched=len(records),
                  source_views=boundary[i]["review_files"],proposed_targets=sum(x["a_id"]==i and
                  x["role"] in {"target","compile_target"} for x in observations.values()),
                  decision="hold",submit_ready="no",finding=proof["finding"]+" "+vis["finding"],
                  next_step=proof["next_step"]+" "+vis["next_step"],
                  g1=previous[i]["g1_scope"],g2=vis["g2"],g3=proof["g3"],g4=vis["g4"],g5=proof["g5"],
                  g6="方法调优用途未确认，未见正式签署。"))
    require(sum(x["matched"] for x in out)==32 and sum(int(x["source_views"]) for x in out)==24,"totals")
    return {P/"cases.csv":table(out)}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true")
    compare(make(),p.parse_args().create)
    print("4 reviews, 32 normal observations in first pass, no formal submissions.")
