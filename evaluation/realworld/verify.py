#!/usr/bin/env python3
"""Verify the read-only P5.127 handoff offline. Never compile or run package code."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INP = ROOT / "Miragent-L62"
OLD = ROOT / "evaluation/execution/regression_review/P5.123"
FROZEN = HERE / "frozen90"
DATA = HERE / "legacy62"
HANDOFF = HERE / "P5.127"
BASE = "6b863fc1d44872821eaf5a045d3ada76cc88101e"
SCOPE = "89bb1d9d2b18276cd324703767c2691decfb1187f70945ba513a005d89dea231"
ARCHIVES = "9397f905d7426dc4d5e421b2ceb6a9db01b7d7cd81e1fd18ad1ed9789d0b7b95"
SEAL = "882100a854fefef3a6fa945853e812296b75585c302ea32f86a6db382e423d99"


def check(cond, reason):
    if not cond:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def raw(p):
    check(p.resolve() == p and p.is_file(), "missing or redirected " + p.name)
    return p.read_bytes()


def digest(p):
    return sha(raw(p))


def fingerprint(d):
    return sha(json.dumps(d, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode())


def obj(p):
    return json.loads(raw(p))


def rows(p):
    return [json.loads(line) for line in raw(p).splitlines()]


def keyed(p, field="id"):
    data = rows(p)
    index = {r[field]: r for r in data}
    check(len(index) == len(data), "duplicate in " + p.name)
    return index


def csvrows(p):
    return list(csv.DictReader(io.StringIO(raw(p).decode("utf-8-sig"))))


def safe_name(name):
    a = PurePosixPath(name)
    check(not a.is_absolute() and a.parts and name == a.as_posix()
          and not {"..", ".git"}.intersection(a.parts)
          and "\\" not in name and ":" not in name
          and not any(ord(c) < 32 for c in name), "unsafe path")
    return a


def original90():
    check(digest(FROZEN / "seal.json") == SEAL, "P5.123 baseline seal")
    seal = obj(FROZEN / "seal.json")
    check(seal["parent"] == BASE, "parent")
    for name, expected in seal["sha256"].items():
        check(digest(FROZEN / name) == expected, "frozen " + name)
    for name in ("formal.jsonl", "admitted.jsonl"):
        check(raw(FROZEN / name) == raw(OLD / name), "P5.123 drift " + name)
    formal = keyed(FROZEN / "formal.jsonl", "a_id")
    admitted = keyed(FROZEN / "admitted.jsonl", "a_id")
    selected = [x for x in rows(OLD / "freeze.jsonl") if x["in_freeze"]]
    check(rows(FROZEN / "freeze.jsonl") == selected, "freeze selection")
    check(len(formal) == len(selected) == 90 and set(formal) == set(admitted)
          == {r["a_id"] for r in selected}, "frozen identities")
    req = csvrows(FROZEN / "requirements.csv")
    check(req == [r for r in csvrows(OLD / "requirements.csv") if r["a_id"] in formal],
          "configuration drift")
    totals = Counter(r["a_id"] for r in req)
    check(len(req) == 256 and len({r["group"] for r in admitted.values()}) == 84
          and sum(r["goals"] for r in admitted.values()) == 132, "frozen totals")
    for n, row in admitted.items():
        check(row["contract"] == formal[n]["contract"] and
              totals[n] == row["configurations"] == row["passed"], n)
    return set(formal)


def handoff(active):
    check(digest(HANDOFF / "worklist.jsonl") == SCOPE, "worklist changed")
    work = keyed(HANDOFF / "worklist.jsonl")
    src = keyed(DATA / "sources.jsonl")
    eng = keyed(DATA / "engineering.jsonl")
    scope = keyed(DATA / "scope.jsonl", "case")
    obs = keyed(DATA / "function-records.jsonl")
    tasks = keyed(INP / "input_manifest.jsonl", "a_id")
    notes = csvrows(HANDOFF / "worklist.zh.csv")
    ids = ["L-%03d" % n for n in range(1, 63)]
    check(all(list(d) == ids for d in (work, src, eng, obs, tasks)) and
          [r["编号"] for r in notes] == ids and len(scope) == 62, "62 IDs")
    check(sorted(scope) == [w["case"] for w in work.values()], "CVE census")
    check(Counter(x["disposition"] for x in work.values()) ==
          {"same_formal": 9, "same_excluded": 5, "review": 48}, "dispositions")
    check(Counter(x["stage"] for x in work.values()) ==
          {"P5.124": 14, "P5.128": 6, "P5.129": 22, "P5.130": 8,
           "P5.131": 10, "P5.132": 2}, "stage counts")
    skipped = set(keyed(OLD / "pending.jsonl", "a_id"))
    hist = keyed(DATA / "history.jsonl")
    check(set(hist) == {k for k in ids if work[k]["stage"] == "P5.128"}
          and all(h["admitted"] is False for h in hist.values()), "history scope")
    for k, zh in zip(ids, notes):
        w, s, t, o, e = work[k], src[k], tasks[k], obs[k], eng[k]
        c = w["case"]
        link = scope[c]
        check(c == t["case_id"] == s["case"] == o["case"] == e["case"] == zh["CVE"], k)
        check(t == obj(INP / "cases" / k / "task.json"), k + " task")
        check(w["package"] == t["crate"] == s["package"] == link["project"] == zh["包名"]
              and s["version"] == t["vulnerable_version"] == w["version"] == zh["原版"]
              and w["comparison"] == s["fixed"], k + " source")
        check(e["tree"] == t["source_tree_sha256"] and t["source_sha256"] == s["original_sha256"]
              and t["harness_projects"] == [] and t["source_checksum_verified"] is True
              and t["harness_status"] == "pending_evidence_binding", k + " input")
        check(w["disposition"] == link["disposition"] and w["covered_by"] == link["counterpart"]
              and w["related_distinct"] == link["related_distinct"] and w["admitted"] is False
              and w["added"] == 0 and zh["本次新增"] == "0" and zh["下一步"] == w["next_action"],
              k + " status")
        n = w["covered_by"]
        check(n in active if w["disposition"] == "same_formal" else
              n in skipped if w["disposition"] == "same_excluded" else n is None, k + " mapping")
        tests = o["selectors"]
        counts = Counter(x["comparison"] for x in tests)
        check(len({x["selector"] for x in tests}) == len(tests) and o["scope"] == "function_only"
              and counts == w["function_only"]["results"]
              and (counts["pass"] == len(tests)) == o["all_reduced_reference_pass"], k + " scope")
    check(sum(len(o["selectors"]) for o in obs.values()) == 144
          and sum(o["all_reduced_reference_pass"] for o in obs.values()) == 38
          and sum(obs[k]["all_reduced_reference_pass"] for k in ids if work[k]["stage"] != "P5.124") == 32,
          "function-level census")
    return tasks, src, eng, obs


def unpack(a, archive, dst):
    files, names = {}, set()
    size = repeats = 0
    with tarfile.open(archive, mode="r:*") as tar:
        for m in tar:
            path = safe_name(m.name)
            check(path.parts[0] == a["tree"] and (m.isdir() or m.isreg()), "tar member type")
            if m.isdir():
                continue
            check(len(path.parts) > 1 and 0 <= m.size < 65000000 and
                  size + m.size < 220000000 and len(files) < 55000, "tar bounds")
            rel = path.relative_to(a["tree"]).as_posix()
            data = tar.extractfile(m).read()
            check(len(data) == m.size, "truncated member")
            if rel in files:
                check(a["tree"] == "telemetry-0.1.1" and rel == "Cargo.toml"
                      and not repeats and files[rel] == sha(data), "duplicate member")
                repeats += 1
                continue
            tag = unicodedata.normalize("NFD", rel.casefold())
            check(tag not in names, "case collision")
            names.add(tag)
            size += m.size
            files[rel] = sha(data)
            if dst:
                f = dst / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                with f.open("xb") as out:
                    out.write(data)
                if m.mode & 0o111:
                    f.chmod(0o700)
    check(fingerprint(files) == a["tree_sha256"] and len(files) == a["files"]
          and files[a["manifest"]] == a["manifest_sha256"] and size == a["unpacked_bytes"]
          and repeats == a["duplicate_identical"]
          and sum(n.endswith(".rs") for n in files) == a["rust_files"], a["archive"] + " tree")


def verify_archives(tasks, src, eng, deep, dst):
    check(digest(DATA / "archive-index.jsonl") == ARCHIVES, "archive index changed")
    all_archives = keyed(DATA / "archive-index.jsonl", "archive")
    seen = {"source": set(), "comparison": set()}
    for a in all_archives.values():
        ps = [ROOT / safe_name(n) for n in a["paths"]]
        for p in ps:
            check(p.stat().st_size == a["bytes"] and digest(p) == a["sha256"], p.name)
        prev = None
        for k in a["ids"]:
            check(k not in seen[a["role"]], k + " duplicate package binding")
            seen[a["role"]].add(k)
            t = tasks[k]
            if a["role"] == "source":
                check(INP / "cases" / k / t["source_archive"] in ps and
                      t["source_tree"] == "source/" + a["tree"] and
                      t["manifest"] == t["source_tree"] + "/" + a["manifest"] and
                      t["source_sha256"] == a["sha256"] and eng[k]["tree"] == a["tree_sha256"]
                      and eng[k]["manifest"] == a["manifest_sha256"], k + " source archive")
                tree = dst / "Miragent-L62/cases" / k / t["source_tree"] if dst else None
            else:
                check(src[k]["reference_sha256"] == a["sha256"]
                      and eng[k]["reference_tree"] == a["tree_sha256"]
                      and eng[k]["reference_manifest"] == a["manifest_sha256"], k + " reference archive")
                tree = dst / "upstream-comparisons" / a["tree"] if dst else None
            if dst and prev and tree != prev:
                shutil.copytree(prev, tree)
            if (deep or dst) and prev is None:
                unpack(a, ps[0], tree)
            prev = tree or True
    check(len(all_archives) == 94 and sum(a["role"] == "source" for a in all_archives.values()) == 54
          and seen["source"] == set(tasks) and len(seen["comparison"]) == 44
          and seen["comparison"] == {k for k in tasks if src[k]["fixed"]}, "package totals")


def controlled(root, obs, eng):
    p = root.resolve() / "legacy65-intake"
    for k, o in obs.items():
        c = o["case"]
        check(digest(p / "engineering" / k / "binding.json") == eng[k]["binding_sha256"], k)
        for mode in ("paired", "strict"):
            d = p / "reference" / mode / c
            check(digest(d / "summary.json") == o["comparison_summary"][mode], k + " summary")
            for x in o["selectors"]:
                sd = d / x["selector"]
                check(digest(sd / "receipt.json") == x["receipts"][mode], k + " receipt")
                r = obj(sd / "receipt.json")
                check(r["stdout"] == digest(sd / "output") and r["stderr"] == digest(sd / "diagnostic")
                      and r["result"] == x["comparison"] and r["selector"] == x["selector"]
                      and r["case"] == c and r["suite"] == o["v2"]["test.rs"], k + " function record")
    print("Controlled side: 62 bindings and 288 reduced comparison receipts verified.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--deep", action="store_true", help="verify every tree without writing files")
    ap.add_argument("--restore", type=Path, help="unpack into a NEW directory outside this checkout")
    ap.add_argument("--controlled", type=Path, help="optional local Miragent-A120-private directory")
    args = ap.parse_args()
    os.umask(0o077)
    for ln in raw(HANDOFF / "SHA256SUMS").decode().splitlines():
        h, name = ln.split("  ", 1)
        check(digest(ROOT / safe_name(name)) == h, name + " digest")
    active = original90()
    tasks, src, eng, obs = handoff(active)
    if args.controlled:
        controlled(args.controlled, obs, eng)
    if args.restore:
        dst = args.restore.expanduser().resolve()
        check(not dst.exists() and dst != ROOT and ROOT not in dst.parents and dst.parent.is_dir(),
              "choose a new path outside the checkout under an existing directory")
        with tempfile.TemporaryDirectory(dir=dst.parent) as scratch:
            out = Path(scratch) / "output"
            shutil.copytree(INP, out / "Miragent-L62", symlinks=True,
                            ignore=shutil.ignore_patterns(".git", ".DS_Store"))
            check(not any(p.is_symlink() for p in out.rglob("*")), "unexpected link")
            verify_archives(tasks, src, eng, True, out)
            check(not dst.exists(), "destination changed")
            out.rename(dst)
        print("Restored 62 source directories and 40 separate comparisons.")
    else:
        verify_archives(tasks, src, eng, args.deep, None)
    print("P5.127 | frozen 90 (84 groups, 132 goals, 256 configs) | added 0 | total 90")
    print("L62 | 9 aliases + 5 excluded + 48 candidates | 54 original + 40 comparison archives")
    if args.deep or args.restore:
        print("All 94 archive trees and Cargo manifests verified. No package code executed.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, tarfile.TarError) as exc:
        sys.exit("Verification failed: " + str(exc))
