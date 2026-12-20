"""Join approved historical metadata and new legal observations. No candidate program execution."""
from pathlib import Path
import sys
from collections import Counter
import argparse
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/"admission"))
from policy import (catalog,check,load,materialize,csv_bytes,unique,VERSION)
from verify import verify


def run():
    added=[dict(r,origin="p52_compile",scoring="no",evidence="next/pilots/compile/"+r["evidence"])
           for r in load(P/"compile/new_scenarios.csv")]
    tasks,scenes=catalog(added)
    records=load(P.parent/"admission/initial.json")["records"]
    check(records==[], "initial scan changed")
    fresh=materialize(tasks,scenes,records)
    verify(tasks,scenes,records,*fresh,VERSION)
    supplied=unique(load(P/"compile/cases.csv")+load(P/"runtime/cases.csv"))
    check(set(supplied)=={"A-062","A-074","A-075","A-119"},"scope")
    catalog_by_id=unique(scenes,"scenario_id")
    scope=unique(load(P/"runtime/scenarios.csv"),"scenario_id")
    check(set(scope)=={k for k,v in catalog_by_id.items() if v["a_id"] in {"A-062","A-074"}},"scope changed")
    for sid,s in scope.items():
        check(s["role"]==catalog_by_id[sid]["role"] and s["decision"]=="hold" and s["scoring"]=="no",sid)
    pilots=[]
    for task in fresh[0]:
        i=task["a_id"]
        if i not in supplied:continue
        packet=supplied[i]
        track=task["track"]
        check(packet["decision"]==task["decision"]=="hold" and
              all(packet[k].strip() for k in ["finding","next_step",*["g"+str(n) for n in range(1,7)]]),i)
        receipts=load(P/track/"receipts.json")
        check(receipts["target_runs"]==0,i)
        current=[r for r in receipts["rows"] if r["a_id"]==i]
        for r in current:
            ref="reference_sha256" if r["side"]=="reference" else "source_sha256"
            check(r["archive_sha256"]==task[ref],i)
            if track=="runtime":
                check(r["scenario_id"] in scope and all(p["code"]==0 for p in r["stages"]),i)
            else:
                check(r["matched"] is True,i)
        cnt=Counter(r["side"] for r in current)
        n=4 if track=="runtime" else 2
        check(cnt["reference"]==cnt["old"]==n and cnt["projection"]==(4 if i=="A-062" else 0),i)
        ids=[r["scenario_id"] for r in scenes if r["a_id"]==i]
        target=[k for k in ids if catalog_by_id[k]["role"] in {"target","compile_target"}]
        check(len(target)==(1 if i=="A-119" else 2),i)
        if track=="runtime":check(all(scope[k]["proposed_scope"]=="required_proposal" for k in target),i)
        pilots.append(dict(a_id=i,track=track,proposed_targets=" ".join(target),known_scenarios=len(ids),
                    normal_runs=len(current)-cnt["projection"],projection_runs=cnt["projection"],target_runs=0,
                    decision="hold",evidence=track+"/cases.csv#"+i,next_step=packet["next_step"]))
    return csv_bytes(pilots)


if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("--create",action="store_true")
    content=run()
    out=P/"index.csv"
    if arg.parse_args().create:
        with out.open("xb") as f:f.write(content)
    check(out.read_bytes()==content,"pilot index drift")
    print("4 pilots, 7 proposed targets, 24 normal and 4 projected endpoints, zero new target runs")
