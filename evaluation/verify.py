"""Audit this snapshot, including provenance and recorded preflight results. No Rust runs."""
import argparse
import csv
import io
import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from controls import EXPECTED
from stage import DATA, HERE, PKG, require, rows, sha, stage, sums, verified

SOURCE_SUMS = "a5188dba1b27c06817f5271f63263ba5db6187476fc773579e1e3f0afe219c4e"
CATALOG = "3904876690a8d766fcf70459e92ce7ea50c39d53744081e897ca1f3c1996fbb9"
RUN = HERE/"results"/"macos-arm64"


def readcsv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))


def validate():
    require(sha((PKG/"SHA256SUMS").read_bytes())==SOURCE_SUMS, "wrong base checksums")
    doc=next(PKG.parent.glob("Miragent *120*.md"))
    require(sha(doc.read_bytes())==CATALOG, "wrong catalog")
    idx=sums()
    require(len(idx)==6541, "incomplete index")
    for p in idx:
        verified(p,idx)
    cases,projects,history=rows("cases.jsonl"),rows("projects.jsonl"),rows("history.jsonl")
    require(len(cases)==len(history)==120 and len(projects)==70,"rows")
    require([x["a_id"] for x in cases]==["A-%03d"%i for i in range(1,121)],"IDs")
    require(len({x["case_id"] for x in cases})==120,"case_id")
    require(len({x["source_sha256"] for x in cases})==116,"archives")
    require(len({x["crate"] for x in cases})==112,"crate count")
    require({x["a_id"] for x in cases if x["track"]=="compile"}==
            {"A-075","A-078","A-082","A-119"},"track")
    require(sum(x["reference_compile_rejection_confirmed"] for x in cases)==29,"gates")
    require(sum(x["api_contract_change"] is None for x in cases)==58,"unknown API")
    require(sum(x["fixed_version"] is None for x in cases)==9,"endpoint semantics")
    require(Counter(x["queue"] for x in cases)==dict(relocate=32,dependencies=14,adapter_review=5,
            trace_original=54,trace_provenance=11,compile_only=4),"queues")
    missing=readcsv(DATA/"recovery.csv")
    require(len(missing)==69 and sum(r["priority"]=="1" for r in missing)==26,"recovery priority")
    require({r["case_id"] for r in missing}=={r["case_id"] for r in readcsv(PKG/"missing_trigger_files.csv")},
            "recovery set")
    require(sum(bool(r["evidence_batch_hint"]) and r["evidence_batch_hint"]!=r["snapshot_batch"]
                for r in missing)==28,"evidence origin")
    orig={r["a_id"]:r for r in readcsv(PKG/"index.csv")}
    by_id={r["a_id"]:r for r in cases}
    links={}
    for x,h in zip(cases,history):
        cid=x["a_id"]
        require(h["a_id"]==cid and h["catalog_line"]==x["catalog_line"],"history join")
        require(x["source_sha256"]==orig[cid]["source_sha256"]==idx[x["source_archive"]],"archive identity")
        require(x["case_id"]==orig[cid]["case_id"] and x["version"]==orig[cid]["vulnerable_version"],cid)
        for k in [x["repository"], x["source_sha256"], *x["fix_commits"]]:
            if k:
                require(links.setdefault(k,x["split_group"])==x["split_group"],"split across shared sources")
        require(x["diagnostic_file"] is None and x["approved_oracle"] is None and
                x["evidence_state"]=="historical_only","unexpected change in frozen base evidence")
    runs=readcsv(RUN/"preflight.csv")
    observed={(r["a_id"],r["project"]):r for r in runs}
    expected=set()
    with tempfile.TemporaryDirectory() as tmp:
        for cid,x in by_id.items():
            ps=[p for p in projects if p["a_id"]==cid]
            require(len(ps)==x["harness_projects"],"project mismatch")
            if not ps or set(x["flags"]) & {"adapter_review","external_paths"}:
                continue
            receipt=stage(x,ps,Path(tmp)/cid,idx)
            for p in receipt:
                key=(cid,p["project"])
                expected.add(key)
                r=observed[key]
                require(p["lock_sha256"]==r["lock_sha256"] and r["declared_target"]=="matched",key)
                require(r["typecheck"]=="not_run" or r["resolved_target"]=="matched",key)
    require(expected==set(observed) and len(expected)==len(runs)==56,"missing staged result")
    require(Counter(x["resolved_target"] for x in runs)=={"matched":36,"offline_unavailable":20},
            "resolution snapshot")
    require(Counter(x["typecheck"] for x in runs)=={"passed":31,"not_run":24,"cargo_rejected":1},
            "typecheck snapshot")
    controls=[json.loads(x) for x in (RUN/"controls.jsonl").read_text().splitlines()]
    require(len(controls)==9 and {r["a_id"] for r in controls}==set(EXPECTED),"control suite")
    for r in controls:
        cid=r["a_id"]
        key=(cid,r["project"])
        path="cases/%s/harness-original/%s/src/bin/legal_control.rs"%key
        require(r["archive_sha256"]==by_id[cid]["source_sha256"] and r["control_sha256"]==idx[path],key)
        require(observed[key]["typecheck"]=="passed" and r["role"]=="legal_control_only",key)
        require(r["exit_code"]==0 and r["matched"] and r["stdout"].strip()==EXPECTED[cid],key)
    return cases,runs,controls


def readiness(cases,runs,controls):
    groups=defaultdict(list)
    for r in runs:
        groups[r["a_id"]].append(r)
    result=[]
    for c in cases:
        cid=c["a_id"]
        jobs=groups[cid]
        resolved=sum(x["resolved_target"]=="matched" for x in jobs)
        passed=sum(x["typecheck"]=="passed" for x in jobs)
        ctrl=any(r["a_id"]==cid for r in controls)
        if not jobs:
            next_step= "external_paths" if "external_paths" in c["flags"] else c["queue"]
        elif resolved<len(jobs):
            next_step="supply_locked_cache"
        elif any(x["typecheck"]=="cargo_rejected" for x in jobs):
            next_step="review_build_difference"
        elif passed<len(jobs):
            next_step="check_additional_builds"
        elif not ctrl:
            next_step="validate_control"
        else:
            next_step="verify_target_and_reference"
        result.append({"a_id":cid,"case_id":c["case_id"],"crate":c["crate"],"version":c["version"],
              "track":c["track"],"split_group":c["split_group"],"queue":c["queue"],
              "original_projects":c["harness_projects"],"staged":len(jobs),"resolved":resolved,
              "typechecked":passed,"legal_control":"matched" if ctrl else "not_run",
              "target_replay":"not_run","reference_replay":"not_run","eligible":"no",
              "next_step":next_step})
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true",help="refresh derived status table from committed receipts")
    args=parser.parse_args()
    cases,runs,controls=validate()
    status=readiness(cases,runs,controls)
    s=io.StringIO()
    writer=csv.DictWriter(s,fieldnames=list(status[0]),lineterminator="\n")
    writer.writeheader()
    writer.writerows(status)
    path=DATA/"readiness.csv"
    if args.write:
        path.write_bytes(s.getvalue().encode())
    else:
        require(path.read_bytes()==s.getvalue().encode(),"stale readiness.csv")
    print("Verified all 6541 checksums, 120 cases and 56 staging receipts.")
    print(Counter(x["next_step"] for x in status))
    print("Eligible for scoring in this snapshot:",sum(x["eligible"]=="yes" for x in status))


if __name__=="__main__":
    main()
