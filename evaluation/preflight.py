"""Offline Cargo binding checks. No harness binaries or tests are executed."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile
from collections import Counter
from stage import rows, sums, stage, require, sha


def cargo(directory, args, lint_compat=False):
    env = dict(os.environ)
    for k in ("RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER", "RUSTFLAGS",
              "CARGO_ENCODED_RUSTFLAGS", "CARGO_TARGET_DIR"):
        env.pop(k, None)
    if lint_compat:
        env["RUSTFLAGS"]="--cap-lints warn"
    return subprocess.run(["cargo", *args, "--locked", "--offline"], cwd=directory,
                          env=env, capture_output=True, text=True, timeout=150)


def reason(stderr):
    for phrase, result in [("no matching package", "offline_unavailable"),
                           ("failed to download", "offline_unavailable"),
                           ("offline mode", "offline_unavailable"),
                           ("could not find", "missing"),
                           ("lock file", "lock_rejected"), ("lockfile", "lock_rejected")]:
        if phrase in stderr:
            return result
    return "cargo_rejected"


def examine(directory, case, do_check):
    subject = (directory.parent.parent / "subject").resolve()
    expected = (subject / "Cargo.toml").resolve()
    lock = directory / "Cargo.lock"
    row = {"a_id": case["a_id"], "project":directory.name, "staged":"yes",
           "declared_target":"not_checked", "resolved_target":"not_checked",
           "typecheck":"not_run", "lock_sha256":sha(lock.read_bytes()) if lock.exists() else "",
           "runtime":"not_run","typecheck_scope":"none"}
    if not lock.exists():
        row["resolved_target"]="no_lock"
        return row
    base = ["metadata","--format-version","1"]
    result = cargo(directory, base+["--no-deps"])
    if result.returncode:
        row["declared_target"]=reason(result.stderr)
        return row
    meta = json.loads(result.stdout)
    original = [x for x in meta["packages"] if Path(x["manifest_path"]).resolve()==directory/"Cargo.toml"]
    require(len(original)==1, "unexpected project manifest")
    selected = [x for x in original[0]["dependencies"] if x["name"]==case["crate"]]
    require(len(selected)==1 and selected[0].get("path") and
            Path(selected[0]["path"]).resolve()==subject, "misbound declared dependency")
    row["declared_target"]="matched"
    full = cargo(directory, base)
    if full.returncode:
        row["resolved_target"]=reason(full.stderr)
        return row
    m = json.loads(full.stdout)
    root = m["resolve"]["root"]
    node = next(x for x in m["resolve"]["nodes"] if x["id"]==root)
    direct = {x["pkg"] for x in node["deps"]}
    found = [x for x in m["packages"] if x["name"]==case["crate"] and x["id"] in direct]
    require(len(found)==1 and Path(found[0]["manifest_path"]).resolve()==expected and
            found[0]["version"]==case["version"] and found[0]["source"] is None,
            "resolved subject mismatch")
    row["resolved_target"]="matched"
    simple = (len(m["packages"])==2 and all(p["source"] is None for p in m["packages"])
              and not any(set(t["kind"]) & {"proc-macro","custom-build"}
                          for p in m["packages"] for t in p["targets"]))
    if do_check and simple:
        # Restrict to local packages without build scripts or procedural macros.
        args = ["check","--quiet"]
        row["typecheck_scope"]="bins"
        if case["a_id"]=="A-042":
            # common.rs is a support module, not a standalone binary.
            harness=next(p for p in m["packages"] if p["id"]==root)
            bins=[t["name"] for t in harness["targets"] if "bin" in t["kind"] and t["name"]!="common"]
            require(len(bins)==6, "unexpected A-042 targets")
            for name in bins:
                args.extend(["--bin",name])
            row["typecheck_scope"]="six_bins_except_common"
        else:
            args.append("--bins")
        if case["a_id"]=="A-008":
            row["typecheck_scope"]="bins_historical_cap_lints_warn"
        run = cargo(directory, args, case["a_id"]=="A-008")
        row["typecheck"]="passed" if run.returncode==0 else reason(run.stderr)
    require(row["lock_sha256"]==sha(lock.read_bytes()), "lock changed")
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv",type=Path,help="new CSV file")
    ap.add_argument("--check-local",action="store_true",help="type-check only dependency-free pairs")
    args=ap.parse_args()
    inventory, cases, projects = sums(), rows("cases.jsonl"),rows("projects.jsonl")
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        for c in cases:
            cid=c["a_id"]
            if not c["harness_projects"] or set(c["flags"]) & {"adapter_review","external_paths"}:
                continue
            out=Path(tmp).resolve()/cid
            prepared=stage(c,[p for p in projects if p["a_id"]==cid],out,inventory)
            for p in prepared:
                directory=out/"checks"/p["project"]
                result.append(examine(directory,c,args.check_local))
    with args.csv.open("x",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
    print("cases",len({r["a_id"] for r in result}),"projects",len(result))
    for field in ("declared_target","resolved_target","typecheck"):
        print(field,dict(Counter(x[field] for x in result)))


if __name__=="__main__":
    main()
