"""Consolidate technical reviews and rerun the admission rules without changing any prior snapshot."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/"admission"))
from policy import VERSION,HERE,NEXT,PREV,unique,catalog,check,load,csv_bytes,materialize
from verify import verify

WAVES=[("pilots/runtime","pilot", [62,74]),("pilots/compile","pilot",[119,75]),
       ("priority/normal","first",[7,19,29,76]),("priority/normal","second",[20,65,68,73,117]),
       ("priority/compat","third",[5,8,36,42,84,118]),("priority/compile","compile",[78,82])]


def scope():
    return {f"A-{n:03}":(folder,label) for folder,label,ids in WAVES for n in ids}


def reviews():
    spec=scope()
    out={}
    for folder in sorted(set(k for k,_ in spec.values())):
        packet=unique(load(NEXT/folder/"cases.csv"))
        check(set(packet)=={i for i,(k,_) in spec.items() if k==folder},folder)
        for i,r in packet.items():
            check(r["decision"]=="hold" and all(r[k].strip() for k in
                  ["finding","next_step"]+["g"+str(n) for n in range(1,7)]),i)
        out.update(packet)
    return out


def additions():
    out=[]
    for folder,origin in [("pilots/compile","p52_compile"),("priority/normal","p53_normal"),
                          ("priority/compat","p53_compat")]:
        for x in load(NEXT/folder/"new_scenarios.csv"):
            check(scope()[x["a_id"]][0]==folder and x["evidence"]=="receipts.json",folder)
            out.append(dict(x,origin=origin,scoring="no",evidence="next/"+folder+"/"+x["evidence"]))
    check(Counter(x["role"] for x in out)=={"private_regression":17,"legal_control":2},"new scenarios")
    return out


def reconcile():
    added=additions()
    ids=unique(added,"scenario_id")
    t,s=catalog(added)
    initial=load(HERE/"initial.json")["records"]
    check(not initial,"use updated review branch for new decisions")
    tables=materialize(t,s,initial)
    verify(t,s,initial,*tables,VERSION)
    packets=reviews()
    case_ids=unique(t)
    endpoints=defaultdict(list)
    for name in ["normal","compat"]:
        obs=load(P/name/"receipts.json")["rows"]
        for row in obs:
            i=row["a_id"]
            scenario=ids[row["scenario_id"]]
            check(scenario["a_id"]==i and scope()[i][0]=="priority/"+name,i)
            side=row["side"]
            check(side in {"old","reference"} and row["archive_sha256"]==
                  case_ids[i]["source_sha256" if side=="old" else "reference_sha256"],"archive binding")
            expected=(i,side)!=("A-036","reference")
            check(row["matched"] is expected and (scenario["observations"]=="matched")== (i!="A-036"),i)
            endpoints[i].append((side,row.get("profile","dev")))
    check(sum(map(len,endpoints.values()))==32,"endpoint coverage")
    prior=unique(load(PREV/"tasks.csv"))
    results=[]
    for i,(folder,wave) in scope().items():
        if wave=="pilot":continue
        sessions=(["dev","release"] if i=="A-117" else ["dev"]) if wave!="compile" else []
        check(sorted(endpoints[i])==sorted((side,p) for p in sessions for side in ["old","reference"]),i)
        row=packets[i]
        state="阻塞" if i=="A-036" else prior[i]["status"]
        check(state==row.get("status",state),"state mismatch "+i)
        results.append(dict(a_id=i,wave=wave,track=case_ids[i]["track"],batch=case_ids[i]["batch"],
                            prior_status=prior[i]["status"],status=state,primary_endpoints=len(endpoints[i]),
                            paired_profiles=len(sessions)-int(i=="A-036"),target_runs=0,decision="hold",
                            evidence=folder+"/cases.csv#"+i,next_step=row["next_step"]))
    check(len(results)==17 and sum(r["paired_profiles"] for r in results)==15,"P5.3 totals")
    return csv_bytes(results)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--create",action="store_true")
    raw=reconcile()
    output=P/"index.csv"
    if p.parse_args().create:
        with output.open("xb") as f:f.write(raw)
    check(output.read_bytes()==raw,"index drift")
    print("17 reviews, 15 new regression scenarios, 15/16 configuration pairs matched; no admissions")
