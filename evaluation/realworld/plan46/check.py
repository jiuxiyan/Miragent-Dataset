#!/usr/bin/env python3
"""Offline table checks for the 46-task extension. Never runs project code or grants admission."""
import argparse
import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

PLAN = Path(__file__).resolve().parent
RW = PLAN.parent
ROOT = RW.parents[1]
BASE = RW / "frozen90"
WORK = RW / "P5.127" / "worklist.jsonl"
QUEUE = PLAN / "queue.zh.csv"
A_INPUT = ROOT / "Miragent-A120" / "input_manifest.jsonl"
L_INPUT = ROOT / "Miragent-L62" / "input_manifest.jsonl"
FILES = ["input_manifest.jsonl", "admitted.jsonl", "formal.jsonl", "freeze.jsonl",
         "requirements.csv", "status.jsonl"]
ACTIVE = {"review", "admitted", "blocked", "needs_decision", "duplicate_legacy",
          "same_formal", "same_excluded"}
PASS = {"pass", "historical_pass"}
EXCLUDED_STD = {"L-002", "L-004"}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None


def read(p):
    require(p.is_file() and not p.is_symlink(), "missing or redirected " + p.name)
    return p.read_bytes()


def by_id(rows, key, label):
    index = {row[key]: row for row in rows}
    require(len(index) == len(rows), "duplicate " + key + " in " + label)
    return index


def index(path, key="a_id"):
    return by_id([json.loads(b) for b in read(path).splitlines()], key, path.name)


def csv_data(path):
    reader = csv.DictReader(io.StringIO(read(path).decode("utf-8-sig")))
    rows = list(reader)
    require(all(None not in row and None not in row.values() for row in rows), path.name)
    return reader.fieldnames, rows


def line(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def starting_tables():
    subprocess.run([sys.executable, "-I", "-B", str(RW / "verify.py")], check=True,
                   stdout=subprocess.DEVNULL)
    require(hashlib.sha256(read(A_INPUT)).hexdigest() ==
            "248dbbb4723b985efc7bc82639ad87b0036b8de83b883426b3c20d8f3d747909", "A input drift")
    require(hashlib.sha256(read(QUEUE)).hexdigest() ==
            "125d412efd1dc4ca895505f3706c127d56d6e3de70ef9bde1a39f5d982b1d3ae", "queue changed")
    a = index(BASE / "admitted.jsonl")
    w = index(WORK, "id")
    tasks = index(L_INPUT)
    # Overlay the current scope on the immutable P5.127 census.
    require({i for i, x in w.items() if x["package"] == "rust-std"} == EXCLUDED_STD,
            "standard library identity drift")
    for i in EXCLUDED_STD:
        w[i] = dict(w[i], disposition="excluded_std", covered_by=None,
                    next_action="Rust 标准库题已按维护者决定移出本轮，不办理、不计分。")
    todo = {i for i, x in w.items() if x["disposition"] == "review"}
    queue = csv_data(QUEUE)[1]
    require(len(queue) == len(todo) == 46 and {x["编号"] for x in queue} == todo, "46 identities")
    for n, row in enumerate(queue, 1):
        i = row["编号"]
        x = w[i]
        require(row["顺序"] == str(n) and row["CVE"] == x["case"] and row["包名"] == x["package"]
                and row["原版"] == x["version"] and row["阶段"] == x["stage"]
                and row["上游对照"] == (x["comparison"] or "未锁定")
                and row["优先处理"] and row["普通功能回归建议"], "queue " + i)
    data = {f: read(BASE / f) for f in FILES[1:5]}
    data[FILES[0]] = b"".join(s for s in read(A_INPUT).splitlines(keepends=True)
                             if json.loads(s)["a_id"] in a)
    data[FILES[-1]] = b"".join(line(dict(id=i, case=x["case"], status=x["disposition"],
                                         primary=x["covered_by"], note=x["next_action"],
                                         evidence=None)) for i, x in w.items())
    return a, w, tasks, todo, data


def validate(d, baseline):
    a, w, tasks, todo, initial = baseline
    for f in FILES[:-1]:
        require(read(d / f).startswith(initial[f]), "frozen rows changed in " + f)
    state = index(d / FILES[-1], "id")
    require(state.keys() == w.keys(), "status must cover all 62 IDs")
    added = {i for i, s in state.items() if s["status"] == "admitted"}
    excluded = set(index(ROOT / "evaluation/execution/repair/P5.89/cases.jsonl")) - set(a)
    for i, x in state.items():
        y, status = w[i], x["status"]
        require(x["case"] == y["case"] and isinstance(x["note"], str) and x["note"].strip(), i)
        if i not in todo:
            require(status == y["disposition"] and x["primary"] == y["covered_by"], i + " locked")
            continue
        require(status in ACTIVE, i + " unknown status")
        if status in {"same_formal", "same_excluded"}:
            require(x["primary"] in (a if status == "same_formal" else excluded),
                    i + " unmatched A decision")
        elif status == "duplicate_legacy":
            p = x["primary"]
            require(p in todo and p != i and state[p]["status"] not in
                    {"duplicate_legacy", "same_formal", "same_excluded"},
                    i + " missing or chained canonical ID")
        else:
            require(x["primary"] is None, i + " unexpected alias")
        if status in {"admitted", "same_formal", "same_excluded", "duplicate_legacy"}:
            require(digest(x["evidence"]), i + " missing record digest")
        if status != "review":
            require(x["note"] != y["next_action"], i + " replace planning note with outcome")
    active = set(a) | added
    inputs, tab, formal, freeze = [index(d / f) for f in FILES[:4]]
    require(all(set(t) == active for t in (inputs, tab, formal, freeze)), "unequal active IDs")
    cols, reqs = csv_data(d / FILES[4])
    require(cols == csv_data(BASE / FILES[4])[0], "configuration columns")
    by_id(reqs, "binding", FILES[4])
    groups = defaultdict(list)
    for row in reqs:
        groups[row["a_id"]].append(row)
    require(set(groups) == active, "missing or extra requirement IDs")
    for i in active:
        entry, report, raw, frozen = inputs[i], tab[i], formal[i], freeze[i]
        t = groups[i]
        require(frozen["in_freeze"] is True and len(t) == report["configurations"] == report["passed"]
                and len({r["selector"] for r in t}) == report["goals"] and
                all(r["contract"] == report["contract"] == raw["contract"] == frozen["contract"]
                    and r["group"] == report["group"] == raw["group"] and r["result"] in PASS for r in t),
                i + " configuration count, group or contract")
        if i in a:
            continue
        src = tasks[i]
        revised = state[i].get("source_revision")
        if revised is not None:
            require(revised["reason"].strip() and digest(revised["evidence"])
                    and revised["vulnerable_version"].strip()
                    and all(digest(revised[k]) for k in ("source_sha256", "source_tree_sha256")),
                    i + " unbound version change")
            src = {**src, **{k: revised[k] for k in ("vulnerable_version", "source_sha256",
                                                    "source_tree_sha256")}}
        for table, label in [(inputs, "input"), (tab, "admitted"), (freeze, "freeze")]:
            require(table[i].keys() == table["A-001"].keys(), i + " " + label + " keys")
        require(formal["A-001"].keys() <= raw.keys() and raw["conclusion"] == "admitted",
                i + " formal record")
        for key in ("a_id", "case_id", "crate", "vulnerable_version", "source_sha256"):
            require(entry[key] == src[key], i + " input identity " + key)
        require(entry["directory"] == "cases/" + i and entry["source_included"] is True and
                entry["harness_status"] in {"recovered_original_files", "original_trigger_not_recovered"} and
                all(type(entry[k]) is int and entry[k] >= 0 for k in ("harness_project_count",
                                                                       "harness_rust_files")),
                i + " input not bound")
        require((entry["harness_project_count"] > 0 and entry["harness_rust_files"] > 0)
                if entry["harness_status"] == "recovered_original_files"
                else entry["harness_project_count"] == 0 and entry["harness_rust_files"] == 0,
                i + " physical input counts")
        require(raw["original_archive"] == entry["source_sha256"] and
                raw["original_tree"] == src["source_tree_sha256"] and
                raw["original_version"] == entry["vulnerable_version"] == report["original_version"]
                and raw["package"] == entry["crate"] == report["package"] and digest(raw["contract"]),
                i + " package identity")
        rep, candidate = report["repair"], raw["candidate"]
        require(rep.keys() == tab["A-001"]["repair"].keys() and
                all(candidate[k] == rep[k] for k in ("revision", "origin", "patch", "files"))
                and isinstance(rep["revision"], str) and rep["revision"].strip()
                and digest(candidate["result_tree"]) and
                candidate["result_tree"] != raw["original_tree"], i + " one reference")
        require((rep["kind"] == "reference_release" and rep["patch"] is None and
                 digest(raw["reference_tree"]) and raw["reference_tree"] == candidate["result_tree"])
                or (rep["kind"] == "maintainer" and digest(rep["patch"]) and rep["files"]),
                i + " repair identity")
        cfg = by_id(raw["configurations"], "binding", i)
        require(cfg.keys() == {r["binding"] for r in t} == raw["original_evidence"].keys()
                and set(raw["environments"]) == {r["environment"] for r in t}, i + " coverage")
        require(isinstance(report["ordinary"], dict) and report["ordinary"] and raw["ordinary"]
                and report["evidence"].keys() == tab["A-001"]["evidence"].keys()
                and all(type(n) is int and n >= 0 for n in report["evidence"].values())
                and report["original_side_evidence"] and raw["original_ub_evidence"]
                and sum(report["evidence"].values()) == len(t), i + " evidence summary")
        for r in t:
            one = cfg[r["binding"]]
            require(r["status"] == "admitted" and r["revision"] == rep["revision"]
                    and r["profile"] and all(digest(r[k]) for k in ("binding", "client", "selector",
                                          "old_evidence", "candidate_evidence", "environment"))
                    and r["old_evidence"] != r["candidate_evidence"]
                    and raw["original_evidence"][r["binding"]] == r["old_evidence"]
                    and r["candidate_evidence"] == one["receipt"] and str(one["exit_code"]) == "0"
                    and all(one[k] == r[k] for k in ("client", "profile", "selector", "result")),
                    i + " unpaired configuration")
    counts = Counter(state[i]["status"] for i in todo)
    return added, counts, len({x["group"] for x in tab.values()}), len(reqs), sum(x["goals"] for x in tab.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--init", type=Path, help="write a NEW working snapshot, never overwrite")
    mode.add_argument("--stage", type=Path, help="check an existing cumulative snapshot")
    parser.add_argument("--previous", type=Path, help="prior cumulative snapshot, defaults to P5.127")
    args = parser.parse_args()
    baseline = starting_tables()
    before = set()
    if args.previous:
        require(args.init or args.stage, "--previous requires --stage or --init")
        before = validate(args.previous, baseline)[0]
    if not (args.stage or args.init):
        print("Ready: 46 unique tasks across four work phases (2 rust-std cases excluded). No task executed or admitted.")
        return
    path = args.init or args.stage
    if args.init:
        path.mkdir(exist_ok=False)
        for f in FILES:
            content = read(args.previous / f) if args.previous else baseline[-1][f]
            (path / f).write_bytes(content)
    after, counts, groups, configs, goals = validate(path, baseline)
    print("Added", len(after - before), sorted(after - before), "removed", len(before - after),
          sorted(before - after), "legacy", len(after), "total", len(after) + 90)
    print("Groups", groups, "goals", goals, "configurations", configs, "queue", dict(sorted(counts.items())))
    print("Metadata consistency only. Confirm controlled evidence separately.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError, csv.Error) as exc:
        sys.exit("Check failed: " + str(exc))
