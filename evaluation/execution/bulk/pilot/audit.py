"""Join named scenario evidence by exact role, side and configuration. Read-only by default."""
import argparse
import json
from collections import Counter, defaultdict
from originals import EX, HERE, IDS, compare, encoded, keyed, load, require, sha
from common import BASE, fingerprint, table

FILES = [
    "bulk/queue.csv","bulk/pilot/originals.json","bulk/pilot/calibration.csv",
    "admission/review/configurations.csv","admission/scope/scenarios.csv",
    "admission/scope/provenance/matrix.csv","admission/compile/history.csv",
    "admission/v1-candidate.3/scenarios.csv","admission/v1-candidate.3/tasks.csv",
    "admission/visibility/files.csv","admission/visibility/boundary.csv",
    "admission/extension/behavior/history.csv","p2/history/history.json",
    "next/remaining/missing-union.csv","next/priority/normal/receipts.json",
    "p3/controls/receipts.jsonl","p4/controls/receipts.json"
]
ENV = ("recorded_host","rustc","cargo_record","miri_record","profile","features","dependencies","check")


def by_environment(pair):
    old,ref = pair["old"],pair["reference"]
    require(all(old[f] == ref[f] for f in ENV), "environment drift across endpoints")
    return {f:old[f] for f in ENV}


def configure(row, scenario, matrix, archive, runtime, calibration):
    i,s,role,c = [row[k] for k in ("a_id","scenario_id","role","configuration")]
    require(row["approved"] == "no" and scenario["proposed_required"] == "1" and
            (scenario["a_id"],scenario["role"]) == (i,role), "scope mismatch")
    target = role in ("target","compile_target")
    p = {"debug":"dev","baseline":"dev"}.get(c,c) if not target else (
        "no explicit override" if c == "baseline" else c)
    layer = "historical" if target else "pilot"
    matched = [x for x in matrix if (x["a_id"],x["scenario_id"],x["relation"],x["layer"],x["profile"])
               == (i,s,role,layer,p) and x["endpoint"] in ("old","reference")]
    pair = keyed(matched,"endpoint",("old","reference"))
    env = by_environment(pair)
    require(pair["old"]["observations"] == pair["reference"]["observations"], "unpaired counts")
    n = int(pair["old"]["observations"])
    if role == "compile_target":
        runs = [a for a in archive if a["scenario_id"] == s and a["role"] == "target"]
        require(Counter((a["arm"],a["result"]) for a in runs) ==
                Counter({("old","accepted"):n,("reference","rejected"):n}) and
                all(a["feature_scope"] == env["features"] and a["defaults"] == "off" for a in runs),
                "compile baseline")
        a,b = "accepted","compile_rejection"
    elif role == "target":
        obs, = [x for x in runtime[i]["paired_scenarios"] if x["profile"] == c and
                x["role"] == role and s == i + "-H-target-%02d"%x["scenario"]]
        require(obs["records_per_arm"] == n, "historical count")
        a,b = obs["old"], obs["reference"]
    else:
        item, = [x for x in calibration if (x["a_id"],x["scenario_id"],x["profile"]) == (i,s,p)]
        require(item["task_change_verified"] == "no" and n == 1, "calibration scope")
        a,b = "matched","matched"
    return dict(a_id=i,scenario_id=s,role=role,configuration=c,**env,observations_per_arm=n,
                old=a,reference=b,pair_sha256=fingerprint(pair),formal_use="withheld")


def description(rows):
    slots = defaultdict(list)
    for r in rows:
        slots[r["a_id"],r["configuration"]].append(r)
    for (i,c), group in slots.items():
        targets = [r for r in group if r["role"] in ("target","compile_target")]
        public, = [r for r in group if r["role"] == "legal_control"]
        private, = [r for r in group if r["role"] == "private_regression"]
        require(targets and all(all(t[f] == targets[0][f] for f in ENV) for t in targets),
                "unpaired target evidence")
        require(all(public[f] == private[f] for f in ENV), "unpaired controls")
        diffs = [f for f in ENV if targets[0][f] != public[f]]
        require("recorded_host" in diffs and "rustc" in diffs, "review new comparable records")
        yield dict(a_id=i,configuration=c,target_scenarios=len(targets),public=public["scenario_id"],
                   private=private["scenario_id"],recorded_field_differences=" ".join(diffs),
                   comparable="no",reason="平台和工具链不同，不能合并为同配置证据")


def pilots(ids, registry):
    scope = keyed(load(BASE/"scope/scenarios.csv"),"scenario_id")
    matrix = load(BASE/"scope/provenance/matrix.csv")
    proposals = load(BASE/"review/configurations.csv")
    history = load(BASE/"compile/history.csv")
    runtime = keyed(load(EX/"p2/history/history.json")["cases"])
    calibration = load(HERE/"calibration.csv")
    require(len(proposals)==23 and len(set((r["scenario_id"],r["configuration"]) for r in proposals))==23,
            "proposal count")
    required = {x for x,r in scope.items() if r["proposed_required"] == "1"}
    require(len(required)==15 and required == {r["scenario_id"] for r in proposals} and
            len(scope)-len(required)==9, "unregistered proposal")
    require(set(scope) == {s for s,r in registry.items() if r["a_id"] in IDS[:4]}, "coverage")
    require(len([r for r in history if r["role"]=="optin" and r["a_id"]=="A-119" and
                 r["arm"]=="reference" and r["result"]=="accepted"]) == 3, "optional configuration")
    files = load(BASE/"visibility/files.csv")
    require({r["file_id"] for r in files if r["a_id"]=="A-119" and r["upstream_links"]=="1"
             and r["handling"]=="masked"} == {"F03","F04"}, "upstream references")
    for r in load(BASE/"visibility/boundary.csv"):
        require(r["model_release"]=="withheld" and all(r[k]=="0" for k in
                ("diagnostic_files","retrieval_files","private_client_files","reference_packages")), "boundary")
    rows = [configure(x,scope[x["scenario_id"]],matrix,history,runtime,calibration)
            for x in proposals if x["a_id"] in ids]
    separate = [dict(a_id=r["a_id"],scenario_id=s,role=r["role"],observations=registry[s]["observations"],
                     disposition=r["proposal"],action=r["review_action"],formal_use="withheld")
                for s,r in scope.items() if s not in required and r["a_id"] in ids]
    return {"configurations.csv":table(rows),"comparability.csv":table(list(description(rows))),
            "separate.csv":table(separate)}


def later(registry, tasks):
    private = load(EX/"next/priority/normal/receipts.json")
    p3 = [json.loads(r) for r in (EX/"p3/controls/receipts.jsonl").read_text().splitlines()]
    p4 = load(EX/"p4/controls/receipts.json")
    output = []
    for i in IDS[4:]:
        ids = ("old","reference")
        primary = i in IDS[4:6]
        pub = keyed([r for r in (p3 if primary else p4["rows"]) if r["a_id"] == i],"side",ids)
        reg = keyed([r for r in private["rows"] if r["a_id"] == i],"side",ids)
        for side in ids:
            a,b = pub[side],reg[side]
            require(all(a[k]==b[k] for k in ("lock_sha256","manifest_sha256","archive_sha256")),
                    "package or lock drift")
            require(b["archive_sha256"] == tasks[i]["source_sha256" if side=="old" else "reference_sha256"]
                    and b["matched"] and a["control_sha256"] != b["control_sha256"]
                    and b["profile"] == "dev" and len(b["runs"]) == 2, "normal control evidence")
            if primary:
                require(a["tools"] == private["toolchain"] and a["active"] == b["active"] and
                        a["status"] == "matched" and a["profile"]=="dev", "P3 control")
            else:
                require(p4["tools"] == private["toolchain"] and p4["profile"]=="dev" and
                        a["features"]==b["active"][tasks[i]["crate"]]["features"] and
                        a["matched"] and a["subject_sha256"]==b["subject_sha256"], "P4 control")
        for h in load(BASE/"extension/behavior/history.csv"):
            if h["a_id"]!=i:
                continue
            s = h["scenario_id"]
            require(registry[s]["role"]=="target" and registry[s]["a_id"]==i and
                    registry[s]["configurations"]==h["profiles"], "historical identity")
            output.append(dict(a_id=i,scenario_id=s,historical_profiles=h["profiles"],
                old_observations=h["old_target_observations"],incomplete_process=h["old_missing_process_metadata"],
                reference_compile_reject=h["reference_compile_reject"],
                reference_executions=h["reference_runtime_executions"],
                public_control=i+("-P3" if primary else "-P4"),private_control=reg["old"]["scenario_id"],
                normal_profile="dev",normal_pair_sha256=fingerprint([pub,reg]),
                same_settings_proven="no",formal_use="withheld"))
    require(len(output)==6 and sum(int(r["incomplete_process"]) for r in output)==1, "coverage")
    return {"history.csv":table(output)}


def build(stage):
    tasks = keyed(BASE/"v1-candidate.3/tasks.csv")
    registry = keyed(load(BASE/"v1-candidate.3/scenarios.csv"),"scenario_id")
    queue = [r for r in load(EX/"bulk/queue.csv") if r["batch"].startswith("Q1-")]
    require(tuple(r["a_id"] for r in queue)==IDS and all(tasks[i]["decision"]=="hold" for i in IDS),
            "Q1 status or order changed")
    require(not set(IDS).intersection(a for row in load(EX/"next/remaining/missing-union.csv")
                                      for a in row["cases"].split()),"check new lock gaps")
    outputs = {HERE/"inputs.json":encoded({p:sha((EX/p).read_bytes()) for p in FILES})}
    results = []
    for n, ids in enumerate((IDS[:2],IDS[2:4],IDS[4:]),1):
        if stage==14 and n>1:
            break
        target = HERE / ("q1-"+str(n))
        facts = load(target/"findings.csv")
        require(tuple(f["a_id"] for f in facts)==ids and all(all(f.values()) for f in facts),"batch")
        results.extend(facts)
        files = pilots(ids,registry) if n<3 else later(registry,tasks)
        outputs.update({target/p:b for p,b in files.items()})
    if stage==15:
        outputs[HERE/"findings.csv"]=table(results)
    return outputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through",choices=(14,15),type=int,default=14)
    args = parser.parse_args()
    compare(build(args.through))
    print("Verified public Q1 evidence through P5.%d. No releases or approvals."%args.through)
