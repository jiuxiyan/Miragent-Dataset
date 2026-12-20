"""Construct the candidate tables from observed facts and separately captured decisions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
NEXT=HERE.parent
sys.path.insert(0,str(NEXT/"admission"))
from policy import VERSION, PREV, EXEC, catalog, check, csv_bytes, digest, json_bytes
from policy import load, materialize, obj_hash, unique
from verify import verify

OUTPUT=NEXT/VERSION
LEDGER=HERE/"review-ledger.json"
GATE_COLUMNS=["g1_scope","g2_visibility","g3_pair","g4_behavior","g5_binding","g6_approval"]
SOURCES=[("pilots/compile","p52_compile"),("priority/normal","p53_normal"),
         ("priority/compat","p53_compat"),("remaining/coverage","p54_coverage")]


def facts():
    new=[]
    for rel,origin in SOURCES:
        folder=NEXT/rel
        for r in load(folder/"new_scenarios.csv"):
            check(r["evidence"]=="receipts.json" and r["role"] in {"legal_control","private_regression"},rel)
            new.append(dict(r,origin=origin,scoring="no",evidence=f"next/{rel}/"+r["evidence"]))
    rows,scenes=catalog(new)
    previous=unique(load(PREV/"tasks.csv"))
    # An additional mismatch cannot erase an older passing check or be counted as a pass.
    paired={s["a_id"] for s in scenes if s["role"]=="legal_control" and s["observations"]=="matched"}
    check({i for i,t in previous.items() if t["has_legal_pair"]=="1"}<=paired,"lost earlier positive controls")
    prior=unique(load(NEXT/"priority/index.csv"))
    rest=unique(load(NEXT/"remaining/cases.csv"))
    pilots=unique(load(NEXT/"pilots/index.csv"))
    check(len(prior)+len(rest)+len(pilots)==len(rows) and set(prior)|set(rest)|set(pilots)==set(previous),"dispositions")
    for r in rows:
        i=r["a_id"]
        r["has_legal_pair"]=str(int(i in paired))
        if i in prior:r["status"]=prior[i]["status"]
        if i in rest:r["status"]=rest[i]["status"]
        check(r["status"] in {"待复核","阻塞"} and r["decision"]=="hold","candidate scope")
    return rows,scenes


def scan(root,create=False):
    from capture import capture
    record=capture(root,*facts())
    if create:
        with LEDGER.open("xb") as f:f.write(json_bytes(record))
    check(LEDGER.read_bytes()==json_bytes(record),"private decisions changed; use a new version")
    return record


def technical():
    packets={}
    for folder in ["pilots/runtime","pilots/compile","priority/normal","priority/compat",
                   "priority/compile","remaining/recovery"]:
        for i,r in unique(load(NEXT/folder/"cases.csv")).items():
            check(i not in packets and r["decision"]=="hold","technical overlap")
            packets[i]=(folder+"/cases.csv#"+i,r)
    rest=unique(load(NEXT/"remaining/cases.csv"))
    raw=unique(load(EXEC.parent/"data/recovered/cases.csv"))
    visibility=unique(load(NEXT/"remaining/visibility.csv"))
    group=unique(load(NEXT/"remaining/groups/cases.csv"))
    usage=unique(load(NEXT/"remaining/groups/usage.csv"))
    controls=unique(load(NEXT/"remaining/coverage/cases.csv"))
    per_case={}
    for i in sorted(raw):
        v=visibility[i]
        refs=["remaining/visibility.csv#"+i,"remaining/groups/usage.csv#"+i]
        check(v["release"]=="held_for_review" and usage[i]["method_tuning"]=="unknown",i)
        if i in packets:
            path,r=packets[i]
            refs.insert(0,path)
            gates=[r["g"+str(k)] for k in range(1,7)]
            reason,action=r["finding"],r["next_step"]
        else:
            r=rest[i]
            refs.insert(0,"remaining/cases.csv#"+i)
            reason,action=r["finding"],r["next_step"]
            a=raw[i]
            scope=("历史工程视图 "+r["archive_project_views"]+" 份，旧端 "+r["old_views"]+
                   " 份，参考端 "+r["reference_views"]+" 份，待核准任务边界。")
            if i=="A-067":
                pair="限定平台的双端依赖图可解析，完整锁及日志副作用仍待核。"
            elif i in controls:
                pair="新增双端正常行为相符。仍缺同配置目标已核验记录。"
            else:
                pair="历史参考角色摘要 "+a["fixed_arm_hashes"]+" 份，尚未确认本轮可比的目标结果。"
            behavior=("新增正常对照通过，独立回归待核。" if i in controls else
                      "与入口摘要有别的控制材料 "+r["distinct_control_hashes"]+" 份，未证明独立回归。")
            gates=[scope,v["next_step"],pair,behavior,
                   "尚未核验待评补丁与实际工作树绑定。","未见正式签署记录。"]
        if i in group:
            gates[0]+=" "+group[i]["next_step"]
            refs.append("remaining/groups/cases.csv#"+i)
        if i in controls:refs.append("remaining/coverage/cases.csv#"+i)
        if v["priority"]=="hint":
            gates[1]+=" 需单独复核潜在提示，未放行。"
        check(all(x.strip() for x in gates) and reason.strip() and action.strip(),i)
        per_case[i]=(gates,reason,action," | ".join(refs))
    return per_case


def build():
    src,scenarios=facts()
    before=unique(load(PREV/"tasks.csv"))
    ledger=load(LEDGER)
    check(ledger["source"]=="private_review_store" and ledger["version"]==VERSION and
          ledger["indexed_cases"]==len(src) and ledger["catalog_sha256"]==obj_hash([src,scenarios]) and
          ledger["review_validator"]==digest((EXEC.parent/"review.py").read_bytes()),"invalid review ledger")
    records=ledger["records"]
    signed=unique(records)
    tasks,scene,score=materialize(src,scenarios,records)
    audited=verify(src,scenarios,records,tasks,scene,score,VERSION)
    packets=technical()
    gates=[]; holds=[]; excluded=[]; changes=[]
    prior_counts=Counter(x["a_id"] for x in load(PREV/"scenarios.csv"))
    for t in tasks:
        i,d=t["a_id"],t["decision"]
        observed,reason,action,refs=packets[i]
        if i in signed:
            observed[5]="有审核记录，按版本化决定处理。"
        if d in {"admit","merge"}:
            observed=["已由正式证据核准" for g in GATE_COLUMNS]
        gates.append(dict(a_id=i,**dict(zip(GATE_COLUMNS,observed)),review_type="technical" if i not in signed else "reviewed",
                          signoff="none" if i not in signed else "on_file",decision=d,evidence_v2=refs))
        if d=="hold":
            holds.append(dict(a_id=i,track=t["track"],status=t["status"],reason=reason,next_step=action))
        elif d in {"exclude","development"}:
            excluded.append(dict(a_id=i,track=t["track"],decision=d,reason_digest=signed[i]["reason_digest"],
                                 review_digest=t["review_digest"]))
        changes.append(dict(a_id=i,previous_status=before[i]["status"],status=t["status"],
                    prior_pair=before[i]["has_legal_pair"],legal_pair=t["has_legal_pair"],
                    new_scenarios=int(t["known_scenarios"])-prior_counts[i],
                    prior_decision=before[i]["decision"],decision=d,evidence_v2=refs.split(" | ")[0]))
    check(len(holds)+len(excluded)+sum(len(t["members"].split()) for t in score)==len(tasks),"disposition gap")
    summary=load(NEXT/"remaining/summary.json")
    meta=load(HERE/"source.json")
    track_counts={k:sum(x["track"]==k for x in score) for k in ("runtime","compile")}
    by_track={k:dict(Counter(x["status"] for x in tasks if x["track"]==k)) for k in track_counts}
    pair_ids={x["a_id"] for x in tasks if x["has_legal_pair"]=="1"}
    check(len(pair_ids)==summary["with_legal_pair"]["cases"],"legal count")
    # Keep candidate approval counts separate from an official, independently frozen denominator.
    report=dict(version=VERSION,parent_commit=meta["input_commit"],previous_version=PREV.name,
                materials_commit=meta["materials_commit"],review_date=meta["date"],state="candidate_only",
                cases=len(tasks),status=Counter(x["status"] for x in tasks),
                tracks=Counter(x["track"] for x in tasks),reviewed_by_track=by_track,
                decisions=audited["decisions"],formal_review_records=len(records),
                unsigned_reviews=len(ledger["unsigned"]),technical_reviews=len(gates),
                held=len(holds),excluded=len(excluded),scored_by_track=track_counts,scored_tasks=len(score),
                approved_merges=sum(x["decision"]=="merge" for x in tasks),target_replays=0,
                frozen=False,official_denominator=None,repair_rate=None,independent_task_total=None,
                historical_groups=len({x["split_group"] for x in tasks}),isolation_groups=len({x["isolation_group"] for x in tasks}),
                identified_scenarios=len(scene),cases_with_identified_scenarios=len({x["a_id"] for x in scene}),
                new_scenarios=sum(x["new_scenarios"] for x in changes),
                scenario_origins=Counter(s["origin"] for s in scene),scoring_scenarios=audited["scoring_scenarios"],
                complete_scenario_total=None,with_legal_pair=summary["with_legal_pair"],
                pairs_by_track=Counter(x["track"] for x in tasks if x["a_id"] in pair_ids),
                added_legal_pairs_by_case=summary["paired_additions"],missing_registry_archives=summary["missing_union"],
                changed_status={x["a_id"]:[x["previous_status"],x["status"]] for x in changes if x["previous_status"]!=x["status"]},
                decision_ledger_sha256=digest(LEDGER.read_bytes()))
    out={"tasks.csv":csv_bytes(tasks),"scenarios.csv":csv_bytes(scene),"gates.csv":csv_bytes(gates),
         "held.csv":csv_bytes(holds,["a_id","track","status","reason","next_step"]),
         "excluded.csv":csv_bytes(excluded,["a_id","track","decision","reason_digest","review_digest"]),
         "scored.csv":csv_bytes(score,["task_id","track","isolation_group","members","objective_digest","required"]),
         "summary.json":json_bytes(report)}
    return out,csv_bytes(changes)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create",action="store_true",help="create candidate once, never overwrite")
    p.add_argument("--scan",type=Path,help="compare trusted private store with the new ledger")
    p.add_argument("--capture",type=Path,help="create a new ledger once before the first build")
    args=p.parse_args()
    if args.capture:
        scan(args.capture,True)
        return
    if args.scan:scan(args.scan)
    out,changes=build()
    files={OUTPUT/name:raw for name,raw in out.items()}
    files[HERE/"changes.csv"]=changes
    if args.create:
        check(not OUTPUT.exists() and not (HERE/"changes.csv").exists(),"existing output")
        OUTPUT.mkdir()
        for path,raw in files.items():
            with path.open("xb") as f:f.write(raw)
    check({p.name for p in OUTPUT.iterdir()}==set(out),"output inventory drift")
    for path,raw in files.items():
        check(path.resolve()==path and path.read_bytes()==raw,path.name+" differs")
    print(VERSION,"candidate records match; no automatic freeze.")


if __name__=="__main__":
    main()
