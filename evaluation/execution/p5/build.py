"""Rebuild the pre-freeze v1 candidate from disclosed metadata, without running targets."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

P = Path(__file__).resolve().parent
EX = P.parent
E = EX.parent
VERSION = "v1-candidate.1"
PARENT = "de4d6e401e5b289c07b895738d1ad5b1ac42512e"
P4_TRACKER = "e23aaf6ec4ed7a5aa4b3cbdfa862b234200bb7845cda60f091f64b0add0fb9c4"
IDS = {f"A-{n:03}" for n in range(1,121)}
PILOT = {"A-062","A-074"}
COMPILE = {"A-075","A-078","A-082","A-119"}


def need(value, why):
    if not value:
        raise ValueError(why)


def sha(b):
    return sha256(b).hexdigest()


def encoded(x):
    return (json.dumps(x, indent=2, sort_keys=True, ensure_ascii=False)+"\n").encode()


def tab(rows, fields=None):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fieldnames=fields or list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")


def unique(rows, ids=None):
    d = {r["a_id"]: r for r in rows}
    need(len(rows)==len(d) and (ids is None or set(d)==ids), "ID set or duplicate")
    return d


def data(path):
    s = path.read_text(encoding="utf-8-sig")
    if path.suffix == ".csv":
        rr = csv.DictReader(io.StringIO(s, newline=""),strict=True)
        need(rr.fieldnames and len(set(rr.fieldnames))==len(rr.fieldnames), f"columns in {path.name}")
        rows=list(rr)
        need(all(None not in row and None not in row.values() for row in rows), "field count")
        return rows
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in s.splitlines()]
    return json.loads(s)


def p4_tracker():
    # The live table may append P5 columns. Pin the exact received P4 projection.
    rows = data(EX / "cases.csv")
    cols = list(rows[0])[:21]
    old = [{k:r[k] for k in cols} for r in rows]
    need(sha(tab(old))==P4_TRACKER, "P4 fields changed")
    return unique(old,IDS)


def identified_scenarios():
    out = []
    def add(i, code, role, origin, profile, outcome, evidence):
        need(i in IDS, i)
        out.append(dict(a_id=i,scenario_id=code,role=role,origin=origin,
                        configurations=profile,observations=outcome,scoring="no",evidence=evidence))
    h = data(EX/"p2/history/history.json")
    need(h["scope"]=="archived_only" and not h["new_target_runs"], "historical scope")
    for c in h["cases"]:
        i=c["a_id"]
        by_role=defaultdict(list)
        for x in c["paired_scenarios"]:
            by_role[(x["role"],x["scenario"])].append(x)
        for (role,n), rows in by_role.items():
            need(sorted(x["profile"] for x in rows)==["debug","release"], "missing profile")
            states=" | ".join(f"{x['profile']} {x['old']}/{x['reference']} x{x['records_per_arm']}"
                              for x in sorted(rows,key=lambda r:r["profile"]))
            add(i,f"{i}-H-{role}-{n:02}",role,"p2_history","debug release",states,"p2/history/history.json")
    for x in data(P/"compile/scenarios.csv"):
        i=x["a_id"]
        need(i in COMPILE and x["old_accept"]==x["reference_reject"]=="3","compile round counts")
        add(i,x["scenario_id"],"compile_target","compile_history","archived_baseline",
            "accepted/rejected x3","p5/compile/scenarios.csv")
    for x in data(E/"adjudication/controls.csv"):
        i=x["a_id"]
        add(i,i+"-BASE","legal_control","baseline","archived",x["result"],"../adjudication/controls.csv")
    for phase, filename, origin in [
        (1,"p1/public.json","p1_public"), (2,"p2/regression/summary.json","p2_regression"),
        (3,"p3/controls/receipts.jsonl","p3_public"), (4,"p4/controls/receipts.json","p4_public")]:
        payload=data(EX/filename)
        reports=defaultdict(list)
        for r in (payload if isinstance(payload,list) else payload["rows"]):
            reports[r["a_id"]].append(r)
        for i,rows in reports.items():
            profiles=Counter((r.get("profile") or payload["profile"],r["side"]) for r in rows)
            names=sorted({k for k,_ in profiles})
            need(profiles==Counter((p,s) for p in names for s in ("old","reference")),i)
            need(all((r["matched"] is True if "matched" in r else r["status"]=="matched")
                     and len(r["phases"])==3 and all(p["exit_code"]==0 for p in r["phases"]) for r in rows),i)
            need(len({r["test_sha256" if phase==2 else "control_sha256"] for r in rows})==1,"client drift")
            add(i,f"{i}-P{phase}","private_regression" if phase==2 else "legal_control",origin,
                " ".join(names),"matched",filename)
    held=data(EX/"p4/controls/held.json")
    need(held["a_id"]=="A-089" and {r["side"]:r["matched"] for r in held["individual_runs"]}==
         {"old":False,"reference":True}, "changed B06 outcome")
    add("A-089","A-089-P4","legal_control","p4_public",held["profile"],
        "nonzero/matched; cause unresolved","p4/controls/held.json")
    need(len(out)==len({x["scenario_id"] for x in out})==50,"scenario inventory")
    return sorted(out,key=lambda r:r["scenario_id"])


def disposition(ids, votes, candidates):
    # P5 needs all six gates plus actual review authority. Never promote a test result.
    need(len(votes)==len(set(votes)) and set(votes)==ids,"decision scope")
    for i,v in votes.items():
        need(v in {"hold","exclude","admit"},"unknown decision")
        if v=="admit":
            r=candidates[i]
            need(r["approved"] is True and r["validated"] is True and
                 len(r["gates"])==6 and all(x=="pass" for x in r["gates"]) and
                 bool(r["reviewer"].strip()) and bool(r["required_scenarios"]), "unverified admission")
    return {v:sorted(i for i in ids if votes[i]==v) for v in ("hold","exclude","admit")}


def evidence(i,d,old,groups,scanned,public,compile_rows,vis,pilot,archives):
    family=groups[i]["isolation_group"]
    multi=sum(x["isolation_group"]==family for x in groups.values())>1
    origin=archives[i]["recovery"]
    gates=[
        {"missing":"no_entry","builder_record":"builder_only"}.get(origin,
             "shared_boundary_pending" if multi else "scope_pending"),
        "source_triaged" if i in vis else "source_screen_only",
        "historical_only" if i in PILOT or i in COMPILE else "no_comparable_replay",
        "partial_overlap" if i in PILOT else ("public_only" if i in public else "regression_unverified"),
        "calibration_only" if i in PILOT else "candidate_binding_unverified",
        scanned[i]]
    if i=="A-082":gates[2]="weakened_semantics"
    if i=="A-089":gates[2]="control_disagreement"
    if i in {"A-005","A-036"}:gates[3]="adaptation_pending"
    if d["evidence"] in {"paired_records","runtime_history","aggregate","partial_records"}:
        gates[2]="historical_only"
    links=["lineage/assignments.csv","review-scan.json"]
    reason=old["阻塞与恢复条件"]
    action=old["下一步"]
    if i in public:
        links.extend(["controls/cases.csv","visibility/cases.csv"])
        if i not in PILOT:
            action+=public[i]["next_step"]
    if i in PILOT:
        links.append("pilot/review.json")
        reason+=" 历史目标与本轮合法对照的平台和工具链不同，私有回归仅提供补充观察。"
        action=pilot[i]["next_step"]+vis[i]["next_step"]
    if i in COMPILE:
        links.extend(["compile/cases.csv","compile/scenarios.csv"])
        reason=compile_rows[i]["finding"]
        action=compile_rows[i]["next_step"]
    if i in {"A-067","A-118"}:
        reason+=" 两个旧发行包指向同一上游仓库，P5 采用共同隔离组 A-067。"
    need(reason.strip() and action.strip(), "missing follow-up")
    return gates,reason,action," | ".join(f"{s}#{i}" for s in links)


def build():
    old=p4_tracker()
    cases=unique(data(E/"data/cases.jsonl"),IDS)
    endpoints=unique(data(E/"data/endpoints.csv"),IDS)
    archive=unique(data(E/"data/recovered/cases.csv"),IDS)
    readiness=unique(data(E/"data/readiness.csv"),IDS)
    routes=unique(data(EX/"p4/dispositions.csv"),IDS)
    groups=unique(data(P/"lineage/assignments.csv"),IDS)
    declared={i for i,r in routes.items() if r["any_matched"]=="1"}
    public=unique(data(P/"controls/cases.csv"),declared)
    vis=unique(data(P/"visibility/cases.csv"),declared)
    pilot=unique(data(P/"pilot/review.json"),PILOT)
    repeated=data(P/"pilot/repeat.json")
    need(repeated["calibration_sha256"]==sha((EX/"p2/binding.json").read_bytes())
         and repeated["calibration_byte_identical"] and len(repeated["normal_regression"])==4
         and all(r["matched"] for r in repeated["normal_regression"]),"pilot repeat")
    compile_rows=unique(data(P/"compile/cases.csv"),COMPILE)
    drafts=unique(data(E/"adjudication/review.jsonl"))
    scan=data(P/"review-scan.json")
    need(scan["validator_sha256"]==sha((E/"review.py").read_bytes()),"review validator changed")
    need(set(scan["cases"])==IDS and Counter(scan["cases"].values())=={"no_record":120},
         "new private review evidence, reconcile separately")
    need(not data(E/"data/recovered/scored.csv"),"historical scored snapshot changed")
    need(len(drafts)==53 and all(r["approved"] is False and r["decision"] is None and
         r["hidden_regression_verified"] is None for r in drafts.values()),"draft status changed")
    need(all(r["decision"]=="hold" for r in list(compile_rows.values())+list(pilot.values())),"review change")
    need(all(r["release"]=="held_for_review" for r in vis.values()),"visible set changed")
    need({i for i,r in groups.items() if r["isolation_group"]!=r["split_group"]}=={"A-118"} and
         groups["A-118"]["isolation_group"]==groups["A-067"]["isolation_group"]=="A-067","new group evidence")
    scenarios=identified_scenarios()
    counts=Counter(x["a_id"] for x in scenarios)
    tasks,holds,gates=[],[],[]
    decisions={}
    gates_names=("g1_scope","g2_visibility","g3_pair","g4_behavior","g5_binding","g6_approval")
    for i in sorted(IDS):
        ca,ep,a,g,d,tracker=cases[i],endpoints[i],archive[i],groups[i],routes[i],old[i]
        for row in (ep,a,tracker,readiness[i],drafts.get(i,ca)):
            need(row["case_id"]==ca["case_id"],i)
        for row in (a,d,tracker,g,readiness[i],drafts.get(i,ca)):
            need(row["split_group"]==ca["split_group"] and row["track"]==ca["track"],i)
        need(ep["source_sha256"]==ca["source_sha256"] and ep["reference_endpoint"]==ca["reference_endpoint"],i)
        need(d["status"]==tracker["本轮状态"] and d["batch"]==tracker["批次"] and
             d["decision"]==tracker["准入决定"]==g["decision"]=="暂缓" and
             d["target_replay"]=="not_run" and a["eligible"]=="no" and g["task_merge"]=="not_approved",i)
        if i in drafts:
            need(all(drafts[i][k]==ep[k] for k in ("source_sha256","reference_sha256")),i)
        if i in public:
            need(int(public[i]["matched_pairs"])>0 and public[i]["scoring_basis"]=="insufficient",i)
        gs,reason,action,links=evidence(i,d,tracker,groups,scan["cases"],public,compile_rows,vis,pilot,archive)
        if i in vis and vis[i]["priority"]=="hint":
            gs[1]="hint_review"
            reason+=" "+vis[i]["finding"]
            action=vis[i]["next_step"]+action
        identity=dict(a_id=i,case_id=ca["case_id"],track=ca["track"],split_group=ca["split_group"],
                      isolation_group=g["isolation_group"])
        # No record in this snapshot authorizes any other disposition.
        decisions[i]={"暂缓":"hold"}[d["decision"]]
        tasks.append(dict(**identity,crate=ca["crate"],version=ca["version"],source_sha256=ca["source_sha256"],
            reference_endpoint=ep["reference_endpoint"],reference_sha256=ep["reference_sha256"],
            batch=d["batch"],known_scenarios=counts[i],has_legal_pair=d["any_matched"],
            target_replay=d["target_replay"],boundary=g["boundary"],status=d["status"],
            decision=decisions[i],evidence_index=d["evidence_index"]))
        gates.append(dict(a_id=i,**dict(zip(gates_names,gs)),review_type="technical",
                          signoff="none",decision=decisions[i],p5_evidence=links))
        holds.append(dict(a_id=i,track=ca["track"],status=d["status"],reason=reason,next_step=action))
    parts=disposition(IDS,decisions,{})
    need(len(parts["hold"])==len(holds)==120 and not parts["admit"] and not parts["exclude"],"scope")
    need(len({r["case_id"] for r in tasks})==120,"duplicate identity")
    totals=Counter(r["status"] for r in tasks)
    summary=dict(version=VERSION, parent_commit=PARENT, materials_commit=data(E/"data/recovered/summary.json")["material_commit"],
        review_date="2026-12-15", review_type="technical", state="candidate_only", frozen=False,
        cases=len(tasks), candidates_by_track=Counter(r["track"] for r in tasks),
        reviewed_by_track={k:Counter(r["status"] for r in tasks if r["track"]==k) for k in ("runtime","compile")},
        status=totals, decisions=Counter(decisions.values()),
        exclusions=len(parts["exclude"]), approved_merges=0,assigned_to_development=0,
        evaluator_calibration=sorted(i for i,r in groups.items() if r["evaluator_calibration"]=="1"),
        method_tuning="unknown", independent_task_total=None,
        prior_split_groups=len({r["split_group"] for r in tasks}),
        isolation_groups=len({r["isolation_group"] for r in tasks}),
        identified_scenarios=len(scenarios),cases_with_identified_scenarios=len(counts),
        origins=Counter(x["origin"] for x in scenarios),complete_scenario_total=None,
        source_projects=sum(a["recovery"] in ("v1","project") for a in archive.values()),
        with_historical_entry=sum(a["recovery"]!="missing" for a in archive.values()),
        initial_project_counts={k:dict(projects=sum(int(r[k]) for r in readiness.values()),
            cases=sum(int(r[k])>0 for r in readiness.values())) for k in ("original_projects","staged","resolved","typechecked")},
        cases_with_legal_pairs=len(declared),legal_matched_profile_pairs=sum(int(r["matched_pairs"]) for r in public.values()),
        draft_reviews=len(drafts), formal_reviews=0, new_target_replays=0,
        gate_evidence={g:Counter(x[g] for x in gates) for g in gates_names},
        scored_by_track={k:0 for k in ("runtime","compile")},scored_tasks=0,
        scoring_scenarios=0,official_denominator=None,repair_rate=None)
    return {"tasks.csv":tab(tasks),"scenarios.csv":tab(scenarios),"gates.csv":tab(gates),
            "held.csv":tab(holds),"excluded.csv":tab([],["a_id","case_id","track","reason","reviewer"]),
            "scored.csv":tab([],["a_id","case_id","track","split_group","isolation_group",
                                 "source_sha256","reference_sha256","scenario_ids","reviewer"]),
            "summary.json":encoded(summary)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create",action="store_true",help="require an unused candidate directory")
    args=parser.parse_args()
    result=build()
    target=P/VERSION
    if args.create:
        target.mkdir(exist_ok=False)
        for k,v in result.items():
            (target/k).write_bytes(v)
    need(not target.is_symlink() and {f.name for f in target.iterdir()}==set(result),"candidate file set")
    for k,b in result.items():
        need(not (target/k).is_symlink() and (target/k).read_bytes()==b, k + " drift")
    print(VERSION,"verified",len(result),"files. Candidate only, no scoring denominator.")


if __name__=="__main__":
    main()
