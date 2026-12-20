"""Evaluate redacted records from the trusted, private review step, not reviewer identities."""
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
NEXT = HERE.parent
EXEC = NEXT.parent
PREV = EXEC / "p5/v1-candidate.1"
VERSION = "v1-candidate.2"
GATES = ("scope", "visibility", "comparability", "behavior", "binding", "review")
IDENTITY = ("a_id", "case_id", "track", "source_sha256", "reference_sha256", "isolation_group")
ROLES = {"target", "compile_target", "private_regression", "legal_control", "supplemental", "profile_probe"}


def check(value, reason):
    if not value:
        raise ValueError(reason)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def obj_hash(obj):
    return digest(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode())


def pin(h):
    return isinstance(h, str) and re.fullmatch("[a-f0-9]{64}", h) and h != "0"*64


def keys(rows):
    result = dict(rows)
    check(len(result) == len(rows), "duplicate JSON key")
    return result


def load(path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as f:
            it = csv.DictReader(f, strict=True)
            check(it.fieldnames and len(it.fieldnames) == len(set(it.fieldnames)), "CSV header")
            rows = list(it)
            check(all(None not in r and None not in r.values() for r in rows), "CSV width")
            return rows
    return json.loads(path.read_bytes(), object_pairs_hook=keys)


def csv_bytes(rows, columns=None):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=columns or list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8-sig")


def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def unique(rows, col="a_id"):
    result = {x[col]:x for x in rows}
    check(len(result) == len(rows) and all(result), "duplicated or empty "+col)
    return result


def index_catalog(rows, scenarios):
    tasks = unique(rows)
    unique(rows, "case_id")
    unique(scenarios, "scenario_id")
    by_case = {i:{} for i in tasks}
    for t in rows:
        check(t["track"] in ("runtime", "compile") and t["isolation_group"] in tasks, "track or group")
        check(pin(t["source_sha256"]) and pin(t["reference_sha256"]), "archive digest")
        check(tasks[t["isolation_group"]]["isolation_group"] == t["isolation_group"], "group alias")
    for s in scenarios:
        i = s["a_id"]
        check(i in tasks and s["scenario_id"].startswith(i+"-") and s["role"] in ROLES, "scenario identity")
        if s["role"] in {"target","compile_target"}:
            check((tasks[i]["track"]=="compile") == (s["role"]=="compile_target"), "wrong target track")
        by_case[i][s["scenario_id"]] = s
    return tasks, by_case


def identity(t, catalog, version):
    return dict(version=version, **{k:t[k] for k in IDENTITY}, catalog_sha256=obj_hash(catalog))


def confirm_roster(rows,version):
    if version=="demo":
        check(all(re.fullmatch(r"DEMO[0-9]+", r["a_id"]) for r in rows),"synthetic scope")
        return
    check(version==VERSION, "wrong candidate version")
    pinned=unique(load(PREV/"tasks.csv"))
    groups=unique(load(EXEC/"p5/lineage/assignments.csv"))
    endpoints=unique(load(EXEC.parent/"data/endpoints.csv"))
    roster=unique(rows)
    check(set(roster)==set(pinned)==set(groups)==set(endpoints)=={f"A-{x:03}" for x in range(1,121)},"official roster")
    for i,t in roster.items():
        check(all(t[k]==pinned[i][k] for k in (*IDENTITY,"crate","version","reference_endpoint","split_group")) and
              all(t[k]==endpoints[i][k] for k in ("case_id","source_sha256","reference_sha256")) and
              all(t[k]==groups[i][k] for k in ("track","split_group","isolation_group")),i+" roster mismatch")


def review_decisions(rows, scenarios, reviews, version=VERSION):
    """Do not infer approval from the existence of a receipt. Mixed inputs are supported."""
    confirm_roster(rows, version)
    tasks, by_case = index_catalog(rows, scenarios)
    records = unique(reviews)
    check(set(records) <= set(tasks), "unknown reviewed candidate")
    decisions = {}
    for i,r in records.items():
        t,sc = tasks[i],by_case[i]
        expected = identity(t,sc,version)
        check(all(r.get(k)==v for k,v in expected.items()), "wrong review identity, catalog, or version")
        d=r["decision"]
        check(d in {"hold","admit","merge","exclude","development"}, "unknown decision")
        check(r.get("signed_off") is True and all(pin(r.get(k)) for k in
              ["reviewer_digest","reason_digest","record_digest"]), "missing review authority")
        check(r.get("method_tuning") in {"used","unused","unknown"}, "tuning provenance")
        decisions[i]=d
    check(len({r["record_digest"] for r in reviews})==len(reviews), "reused approval")
    affected = {r["isolation_group"] for r in reviews
                if r["decision"]=="development" or r["method_tuning"]=="used"}
    approved=set()
    used_evidence={r["record_digest"] for r in reviews}
    for i,r in records.items():
        if decisions[i] not in ("admit","merge"):
            continue
        sc=by_case[i]
        check(r["isolation_group"] not in affected and r["method_tuning"]=="unused"
              and r["group_cleared"] is True, "development overlap or unknown group clearance")
        peers={j for j,t in tasks.items() if t["isolation_group"]==r["isolation_group"]}
        check(all(records.get(j,{}).get("method_tuning")=="unused" for j in peers),
              "incomplete method-use review for shared group")
        proof=r.get("technical_record_sha256")
        check(r["technical_review_valid"] is True and pin(proof) and proof not in used_evidence and
              set(r["gates"])==set(GATES), "missing or reused technical review")
        used_evidence.add(proof)
        for g in GATES:
            ev=r["gates"][g]
            check(ev.get("pass") is True and pin(ev.get("sha256")), "failed or unbound gate: "+g)
            check(ev["sha256"] not in used_evidence, "recycled gate evidence")
            used_evidence.add(ev["sha256"])
        mandatory=r["required"]
        check(isinstance(mandatory,list) and mandatory and len(set(mandatory))==len(mandatory)
              and set(mandatory)<=set(sc), "missing, repeated or foreign scenario")
        check(set(r["observations"])==set(mandatory), "unpaired compulsory scenario")
        check(pin(r.get("approved_environment")) and set(r["contract_digests"])==set(mandatory),
              "missing approved environment or contracts")
        target="compile_target" if r["track"]=="compile" else "target"
        roles={sc[x]["role"] for x in mandatory}
        check({target,"legal_control","private_regression"} <= roles, "missing target or behavioral evidence")
        check(all(x in mandatory for x,y in sc.items() if y["role"]==target), "omitted primary scenario")
        binding=r["binding"]
        check(all(pin(binding.get(k)) for k in ("tree","compiled_tree","patch","receipt_patch","dependency_graph"))
              and binding["tree"]==binding["compiled_tree"] and binding["patch"]==binding["receipt_patch"],
              "worktree or patch mismatch")
        for name, obs in r["observations"].items():
            check(obs["scenario_id"]==name and obs["contract_verified"] is True and
                  obs["tree"]==binding["tree"] and obs["patch"]==binding["patch"] and
                  obs["dependency_graph"]==binding["dependency_graph"], "unbound observation")
            check(pin(obs.get("contract_digest")) and obs["contract_digest"]==r["contract_digests"][name],
                  "wrong scenario contract")
            check(pin(obs["environment"]) and obs["environment"]==obs["reference_environment"]==r["approved_environment"],
                  "incomparable environment")
            for side in ("old_receipt","reference_receipt"):
                h=obs[side]
                check(pin(h) and h not in used_evidence, "missing or reused observation")
                used_evidence.add(h)
        root=r["task_id"]
        check(root in records and decisions[root]=="admit" and
              (i==root)==(decisions[i]=="admit") and tasks[root]["track"]==r["track"]
              and tasks[root]["isolation_group"]==r["isolation_group"], "invalid task merger")
        check(pin(r["objective_digest"]) and r["objective_digest"]==records[root]["objective_digest"],
              "merge scope")
        if decisions[i]=="admit":
            check(r["objective_digest"] not in approved, "duplicated objective")
            approved.add(r["objective_digest"])
    for i,r in records.items():
        if decisions[i]=="admit":
            members=sorted(k for k,v in records.items() if decisions[k] in {"admit","merge"}
                           and v["task_id"]==i)
            check(r["members"]==members and all(records[k]["members"]==members for k in members),
                  "unconfirmed member")
    return {i:decisions.get(i,"hold") for i in tasks}


def materialize(tasks, scenarios, reviews, version=VERSION):
    """One disposition per ID, one scored row per approved objective."""
    decisions=review_decisions(tasks, scenarios, reviews, version)
    by=unique(reviews)
    result=[]
    scored=[]
    required={}
    for row in sorted(tasks,key=lambda x:x["a_id"]):
        i=row["a_id"]
        decision=decisions[i]
        r=by.get(i,{})
        root=r["task_id"] if decision in {"admit","merge"} else ""
        result.append(dict(row,decision=decision,task_id=root,review_digest=r.get("record_digest","")))
        if root:
            required.update({x:root for x in r["required"]})
        if decision=="admit":
            scored.append(dict(task_id=i,track=row["track"],isolation_group=row["isolation_group"],
                         members=" ".join(r["members"]),objective_digest=r["objective_digest"],
                         required=" ".join(sorted(s for k in r["members"] for s in by[k]["required"]))))
    scene=[dict(s,scoring="yes" if s["scenario_id"] in required else "no",
                task_id=required.get(s["scenario_id"],"")) for s in sorted(scenarios,key=lambda x:x["scenario_id"])]
    return result,scene,scored


def catalog(extra=()):
    tasks=load(PREV/"tasks.csv")
    scenes=load(PREV/"scenarios.csv")+list(extra)
    mapping=unique(load(EXEC/"p5/lineage/assignments.csv"))
    endpoints=unique(load(EXEC.parent/"data/endpoints.csv"))
    check(set(unique(tasks))==set(mapping)==set(endpoints), "roster drift")
    for t in tasks:
        i=t["a_id"]
        check(all(t[k]==endpoints[i][k] for k in ("case_id","source_sha256","reference_sha256"))
              and all(t[k]==mapping[i][k] for k in ("track","split_group","isolation_group")),i)
    counts=Counter(s["a_id"] for s in scenes)
    for t in tasks:
        t["known_scenarios"]=str(counts[t["a_id"]])
    index_catalog(tasks,scenes)
    return tasks,scenes
