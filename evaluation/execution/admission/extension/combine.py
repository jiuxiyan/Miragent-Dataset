"""Reconcile logical additions, source selection and usage across the full A120 roster."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import BASE,E,EX,OLD,IDS,PILOTS,compare,encoded,keyed,load,require,table,unique_json

ARMS={"behavior":("p59_history","target","history.csv",{"A-007":1,"A-019":1,"A-029":1,"A-076":3}),
      "coverage":("p59_regression","private_regression","receipts.json",
                  {i:1 for i in ("A-092","A-100","A-110","A-112")})}
EXTRA={"behavior":{"A-036","A-089"},"coverage":{"A-078","A-082","A-067","A-094"}}


def inventory():
    tasks=load(OLD/"tasks.csv")
    keyed(tasks,ids=IDS)
    scenes=load(OLD/"scenarios.csv")
    seen=set(keyed(scenes,"scenario_id"))
    require(len(seen)==73,"previous scenario inventory")
    for arm,(origin,role,source,counts) in ARMS.items():
        rows=load(HERE/arm/"new_scenarios.csv")
        require(Counter(x["a_id"] for x in rows)==counts,"unexpected distribution")
        for x in rows:
            sid=x["scenario_id"]
            require(sid not in seen and sid.startswith(x["a_id"]+"-") and x["role"]==role
                    and x["evidence"]==source,"unbound scenario")
            seen.add(sid)
            scenes.append(dict(x,origin=origin,scoring="no",task_id="",
                               evidence="admission/extension/"+arm+"/"+source))
    counts=Counter(x["a_id"] for x in scenes)
    require(len(counts)==26 and len(scenes)==83 and counts.keys()<=IDS,"inventory coverage")
    return ([dict(t,known_scenarios=str(counts[t["a_id"]])) for t in tasks],
            sorted(scenes,key=lambda s:s["scenario_id"]))


def index(tasks):
    out=[]
    for arm,(_,_,_,counts) in ARMS.items():
        rows=keyed(HERE/arm/"cases.csv",ids=set(counts)|EXTRA[arm])
        for i,x in rows.items():
            t=tasks[i]
            require(t["decision"]==x["decision"]=="hold" and x.get("ready_for_submission","no")=="no"
                    and all(x.get(k,t[k])==t[k] for k in ("track","status","isolation_group")),
                    "candidate disposition mismatch")
            fields={k:x[k] for k in ("finding","next_step","g1","g2","g3","g4","g5","g6")}
            require(all(s.strip() for s in fields.values()),"missing technical review")
            out.append(dict(a_id=i,track=t["track"],status=t["status"],isolation_group=t["isolation_group"],
                        additions=counts.get(i,0),decision="hold",submit_ready="no",
                        source="extension/"+arm+"/cases.csv#"+i,**fields))
    keyed(out)
    require(len(out)==14,"overlapping extension")
    return sorted(out,key=lambda x:x["a_id"])


def breakdown(rows,field):
    out=[]
    for value in sorted({r[field] for r in rows}):
        subset=[r for r in rows if r[field]==value]
        out.append(dict(dimension=field,label=value,ids=len(subset),
              groups=len({r["isolation_group"] for r in subset}),
              public_pairs=sum(int(r["has_legal_pair"]) for r in subset),
              private_matched=sum(r["private_observation"]=="matched" for r in subset),
              target_identified=sum(int(r["known_targets"])>0 for r in subset),
              held_back=sum(r["status"]=="阻塞" for r in subset)))
    return out


def produce():
    ts,scenes=inventory()
    tasks=keyed(ts,ids=IDS)
    cases=index(tasks)
    extension=set(keyed(cases))
    prior=keyed(EX/"next/remaining/groups/usage.csv",ids=IDS)
    refreshed=keyed(BASE/"scope/provenance/usage.csv",ids=PILOTS)
    sources=keyed([json.loads(s,object_pairs_hook=unique_json) for s in
                   (E/"data/cases.jsonl").read_bytes().splitlines()],ids=IDS)
    private=keyed([x for x in scenes if x["role"]=="private_regression"])
    require(set(private)=={i for i,r in tasks.items() if r["has_legal_pair"]=="1"}
            and {i for i,r in private.items() if r["observations"]!="matched"}=={"A-036"},"pair mismatch")
    targets=Counter(x["a_id"] for x in scenes if x["role"] in {"target","compile_target"})
    groups=defaultdict(list)
    roster=[]
    for i,t in sorted(tasks.items()):
        s=sources[i]; usage=refreshed.get(i,prior[i])
        require(all(s[k]==t[k] for k in ("case_id","source_sha256","split_group","track"))
            and usage["isolation_group"]==t["isolation_group"]==prior[i]["isolation_group"]
            and (usage["method_tuning"],usage["cleared_for_evaluation"])==("unknown","no"),"lineage mismatch")
        g=t["isolation_group"]
        groups[g].append(i)
        roster.append(dict(a_id=i,isolation_group=g,track=t["track"],status=t["status"],
            technical_update="pilot" if i in PILOTS else "extension" if i in extension else "carried",
            source_batch=s["snapshot_batch"],family=s["family"],known_targets=targets[i],
            has_legal_pair=t["has_legal_pair"],private_observation=private.get(i,{}).get("observations",""),
            usage_evidence="P5.6" if i in refreshed else "P5.4",method_tuning=usage["method_tuning"],
            cleared_for_evaluation=usage["cleared_for_evaluation"]))
    by=keyed(roster)
    ledger=[dict(isolation_group=g,members=" ".join(ids),member_count=len(ids),
            updates=" ".join(i for i in ids if by[i]["technical_update"]!="carried"),
            tracks=" ".join(sorted({by[i]["track"] for i in ids})),
            source_batches=len({by[i]["source_batch"] for i in ids}),
            method_tuning="unknown",cleared_for_evaluation="no",
            action="共同核实用途，不跨分区" if len(ids)>1 else "核实用途") for g,ids in sorted(groups.items())]
    batches=breakdown(roster,"source_batch")
    families=breakdown(roster,"family")
    require((len(batches),len(families),len(ledger))==(48,7,109),"group or source count")
    summary=dict(reviewed_ids=len(cases),status=Counter(r["status"] for r in cases),
        cohort=Counter(r["technical_update"] for r in roster),isolation_groups=len(ledger),
        multi_id_groups=sum(g["member_count"]>1 for g in ledger),
        cross_batch_groups=sum(g["source_batches"]>1 for g in ledger),
        unknown_usage_groups=len(ledger),unrepresented_batches=sum(b["public_pairs"]==0 for b in batches),
        public_pair_ids=len(private),private_observations=Counter(r["observations"] for r in private.values()),
        identified_target_ids=len(targets),identified_target_and_pair_ids=len(set(targets)&set(private)),
        added_roles=Counter(x["role"] for x in scenes if x["origin"].startswith("p59_")),
        new_submission_ready=0,new_approvals=0,blocks_lifted=0,new_target_runs=0)
    return {HERE/"index.csv":table(cases),HERE/"coverage-by-source.csv":table(batches+families),
            HERE/"roster.csv":table(roster),HERE/"groups.csv":table(ledger),HERE/"summary.json":encoded(summary)}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--create",action="store_true")
    compare(produce(),p.parse_args().create)
    print("14 reviews, 10 new scenarios, 120 IDs reconciled across 109 groups.")
