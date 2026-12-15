"""Rebuild the fixed v1-candidate.3 snapshot from public files, or check the protected store."""
import argparse
from collections import Counter
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/d) for d in ("review","extension",".")]
from common import (BASE,E,EX,OLD,IDS,PILOTS,SIX,VERSION,require,compare,keyed,load,sha,
                    fingerprint,table,encoded)
import engine
import crosscheck
import combine
import packet
OUT=BASE/VERSION
LEDGER=HERE/"review-ledger.json"


def prior():
    source=load(HERE/"source.json")
    require(source["input_commit"]==source["stages"]["P5.9"] and
            source["materials_commit"]==load(OLD/"summary.json")["materials_commit"],"wrong parent")
    for rel,h in source["sha256"].items():
        path=E/rel
        require(path.resolve()==path and path.is_relative_to(E) and sha(path.read_bytes())==h,rel)
    return source


def evaluate(ts,ss,ledger):
    require(ledger["version"]==VERSION and ledger["indexed_cases"]==len(ts)
            and ledger["source"]=="private_case_directories"
            and ledger["validator_sha256"]==sha((E/"review.py").read_bytes())
            and ledger["catalog_sha256"]==fingerprint([ts,ss]),"stale review ledger")
    out=engine.resolve(ts,ss,ledger["records"])
    proof=crosscheck.verify(ts,ss,ledger["records"],out,VERSION)
    require(proof==ledger["independent"],"review cross-check")
    require(not ledger["records"] and not ledger["unsigned"] and not out[2],
            "review state changed, use a successor snapshot")
    return out,proof


def build():
    source=prior()
    compare(combine.produce())
    compare(packet.produce())
    ts,ss=combine.inventory()
    before=keyed(OLD/"tasks.csv",ids=IDS)
    old_gates=keyed(OLD/"gates.csv",ids=IDS)
    old_held=keyed(OLD/"held.csv",ids=IDS)
    old_summary=load(OLD/"summary.json")
    prev_scenes=keyed(OLD/"scenarios.csv","scenario_id")
    ledger=load(LEDGER)
    (tasks,scenes,scores),proof=evaluate(ts,ss,ledger)
    by_id,by_case=engine.registry(ts,ss,VERSION)
    local=load(BASE/"review/pilot-scope.json")
    for i in PILOTS:
        pin=engine.bind(by_id[i],by_case[i],VERSION)
        require(all(local[i][k]==v for k,v in pin.items()) and local[i]["signed_off"] is False,"pilot drift")
    pilot=keyed(BASE/"evidence/cases.csv",ids=PILOTS)
    ext=keyed(BASE/"extension/index.csv")
    require(len(ext)==14 and not set(pilot)&set(ext),"duplicate technical review")
    observations={**pilot,**ext}
    gates=[];held=[];changes=[]
    for r in tasks:
        i=r["a_id"]
        last=before[i]
        added=sorted(set(by_case[i])-prev_scenes.keys())
        require(int(r["known_scenarios"])-int(last["known_scenarios"])==len(added),i)
        require(all(r[k]==last[k] for k in last if k!="known_scenarios"),"unexpected task change")
        h=old_held[i].copy()
        g=dict(old_gates[i],evidence_v3="")
        stage="carried"
        if i in observations:
            entry=observations[i]
            require(entry["decision"]=="hold" and entry["submit_ready"]=="no" and
                    entry["track"]==r["track"] and entry["next_step"] and entry["finding"],"review drift")
            g.update({name:entry["g"+str(n)] for n,name in enumerate(SIX,1)})
            stage="P5.8" if i in pilot else "P5.9"
            g["evidence_v3"]=("evidence/cases.csv#"+i+" | review/outcomes.csv#"+i if i in pilot
                              else "extension/index.csv#"+i+" | "+entry["source"])
            h.update(reason=entry["finding"],next_step=entry["next_step"])
        gates.append(g);held.append(h)
        changes.append(dict(a_id=i,track=r["track"],technical_update=stage,
            previous_scenarios=last["known_scenarios"],scenarios=r["known_scenarios"],
            new_scenarios=len(added),added_ids=" ".join(added),
            previous_status=last["status"],status=r["status"],
            previous_isolation_group=last["isolation_group"],isolation_group=r["isolation_group"],
            previous_decision=last["decision"],decision=r["decision"],
            previous_signoff=old_gates[i]["signoff"],signoff=g["signoff"],
            previous_task_id=last["task_id"],task_id=r["task_id"],
            previous_scoring=int(bool(last["task_id"])),scoring=int(bool(r["task_id"]))))
    pairs=[t for t in tasks if t["has_legal_pair"]=="1"]
    roster=keyed(BASE/"extension/roster.csv",ids=IDS)
    coverage=dict(cases=len(pairs),families=Counter(roster[t["a_id"]]["family"] for t in pairs),
            source_batches=len({roster[t["a_id"]]["source_batch"] for t in pairs}),
            append_batch=sum(roster[t["a_id"]]["source_batch"]=="B20261125-248" for t in pairs))
    require(coverage==old_summary["with_legal_pair"],"public pair drift")
    extra=load(BASE/"extension/summary.json")
    tracks=Counter(t["track"] for t in tasks)
    summary=dict(version=VERSION,state="candidate_only",review_date=source["date"],
        previous_version=old_summary["version"],parent_commit=source["input_commit"],
        materials_commit=source["materials_commit"],cases=len(tasks),tracks=tracks,
        isolation_groups=proof["groups"],historical_groups=len({t["split_group"] for t in tasks}),
        decisions=proof["decisions"],formal_review_records=proof["signed"],
        unsigned_reviews=len(ledger["unsigned"]),decision_ledger_sha256=sha(LEDGER.read_bytes()),
        status=Counter(t["status"] for t in tasks),changed_status={r["a_id"]:[r["previous_status"],r["status"]]
            for r in changes if r["status"]!=r["previous_status"]},
        reviewed_by_track={k:Counter(t["status"] for t in tasks if t["track"]==k) for k in tracks},
        technical_reviews=len(gates),updated_technical_reviews=len(observations),
        carried_technical_reviews=len(gates)-len(observations),
        held=len(held),excluded=0,approved_merges=0,new_scenarios=len(scenes)-len(prev_scenes),
        added_scenarios_by_role=extra["added_roles"],identified_scenarios=len(scenes),
        cases_with_identified_scenarios=len({x["a_id"] for x in scenes}),
        scenario_origins=Counter(s["origin"] for s in scenes),scenario_roles=Counter(s["role"] for s in scenes),
        complete_scenario_total=None,independent_task_total=None,
        scoring_scenarios=proof["scoring_scenarios"],scored_tasks=len(scores),
        scored_by_track={k:sum(x["track"]==k for x in scores) for k in tracks},
        ready_for_submission=0,submitted=0,approved_tasks=0,frozen_tasks=0,
        frozen=False,official_denominator=None,repair_rate=None,target_replays=0,
        with_legal_pair=coverage,pairs_by_track=Counter(p["track"] for p in pairs),added_legal_pairs_by_case=[],
        private_observations=extra["private_observations"],target_and_public_pair_ids=extra["identified_target_and_pair_ids"],
        missing_registry_archives=old_summary["missing_registry_archives"],unknown_usage_groups=extra["unknown_usage_groups"])
    outputs={OUT/"tasks.csv":table(tasks),OUT/"scenarios.csv":table(scenes),OUT/"gates.csv":table(gates),
             OUT/"held.csv":table(held),OUT/"summary.json":encoded(summary),HERE/"changes.csv":table(changes)}
    for name in ("scored.csv","excluded.csv"):
        require(not load(OLD/name),"baseline scope")
        outputs[OUT/name]=(OLD/name).read_bytes()
    return outputs


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scan",action="store_true",help="also compare the private case directories")
    p.add_argument("--private",type=Path,help="override protected cases directory")
    p.add_argument("--create",action="store_true",help="create eight missing artifacts once")
    args=p.parse_args()
    if args.scan or args.private:
        from intake import capture,DEFAULT
        compare({LEDGER:encoded(capture(args.private or DEFAULT,*combine.inventory()))})
    compare(build(),args.create)
    print(VERSION,"83 identified scenarios, 120 holds. No official denominator.")
