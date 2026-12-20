"""Read-only checks for the P5.111 final tables: formal set, interface-contract conflicts and statistics.

Does not build crates, run test programs or issue a score. The conflict records cite receipts that already exist
in the controlled root; this program only re-checks their digests and stated outcomes."""

import argparse
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent
EX = REVIEW.parent
ROOT = EX.parent.parent
FORMAL = EX / "feasibility/P5.95"
HANDOFF = REVIEW / "P5.108"
P110 = REVIEW / "P5.110"
DIGEST = re.compile(r"[a-f0-9]{64}")
STAGE = "P5.111"
CATS = {"send_sync": 8, "dangling_reference": 3, "lifetime_escape": 2, "aliasing_mut": 1, "guard_escape": 1, "uninit_read": 1,
        "raw_pointer_safe_fn": 1, "fabrication_required": 1, "generic_unwind": 1, "dependency_boundary": 1}


def check(ok, what):
    if not ok:
        raise ValueError(what)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda: f.read(1024 * 1024), b""):
            h.update(piece)
    return h.hexdigest()


def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        if p.suffix == ".jsonl":
            return [json.loads(v) for v in f if v.strip()]
        if p.suffix == ".csv":
            return list(csv.DictReader(f))
        return json.load(f)


def keyed(items, key="a_id"):
    d = {x[key]: x for x in items}
    check(len(d) == len(items), "重复键 " + key)
    return d


def check_manifest():
    entries = {}
    for line in (HERE / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        path = (HERE / relative).resolve()
        check(relative not in entries and EX in path.parents and DIGEST.fullmatch(h) and digest(path) == h, "文件摘要不符 " + relative)
        entries[relative] = h
    check({"conflicts.jsonl", "conflicts.zh.json", "formal.jsonl", "pending.jsonl", "ledger.zh.csv", "receipts.jsonl", "requirements.csv", "candidates.jsonl", "summary.json", "verify.py", "README.md"} <= entries.keys(), "缺少版本文件")
    return entries


def check_controlled(root, receipts, conflicts):
    folder = root.expanduser().resolve()
    paths = {}
    for sub, names in (
        ("reference-verification", ("result.json", "outcome.json")),
        ("reference-fixes/receipts", ("outcome.json",)),
        ("reference-fixes/superseded", ("outcome.json",)),
        ("a110-admission", ("result.json", "outcome.json")),
    ):
        base = folder / sub
        check(base.is_dir(), "受控材料不完整 " + sub)
        for name in names:
            for p in base.rglob(name):
                if not p.is_symlink() and base in p.resolve().parents:
                    paths[digest(p)] = p
    streams = 0
    loaded = {}
    for h, info in receipts.items():
        check(h in paths, "缺少回执 " + h[:12])
        p = paths[h]
        r = read(p)
        loaded[h] = (p, r)
        check(r["a_id"] == info["a_id"], "回执编号错误 " + info["a_id"])
        parts = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]}
        for label, z in parts.items():
            for ext in ("stdout", "stderr"):
                log = p.with_name(label + "." + ext)
                check(not log.is_symlink() and digest(log) == z[ext], r["a_id"] + " 日志摘要不符 " + label)
                streams += 1
    # Stated outcomes of the conflict evidence must match the receipts they cite.
    for i, rec in conflicts.items():
        for e in rec["evidence"]:
            p, r = loaded[e["build_receipt"]]
            if e["outcome"] in ("build", "compile_blocked"):
                check(r["status"] in ("reject", "compiler") and r["codes"] and "+".join(r["codes"]) == "+".join(e["codes"]), i + " 构建回执结论 " + e["binding"][:8])
                b = (p.parent / "build.stdout").read_bytes()
                msgs = [x["message"] for x in (json.loads(m) for m in b.splitlines() if m.startswith(b"{")) if x.get("reason") == "compiler-message"]
                codes = sorted({(m.get("code") or {}).get("code") or "rustc" for m in msgs if m["level"] == "error"})
                check(codes == sorted(set(e["codes"])), i + " 编译错误码 " + e["binding"][:8])
            if "receipt" in e:
                p0, q = loaded[e["receipt"]]
                raw = q["result"]["status"]
                # Same rule as the frozen P5.105 evidence: a bare lifetime error in the interpreter run is a build rejection.
                if raw == "review" and b"error: lifetime may not live long enough" in (p0.parent / "observed.stderr").read_bytes():
                    raw = "build"
                check(raw == e["outcome"], i + " 运行回执结论 " + e["binding"][:8])
            if "original_receipt" in e:
                check(loaded[e["original_receipt"]][1]["result"]["status"] == "diagnostic", i + " 原版诊断 " + e["binding"][:8])
    print(f"已核对 {len(receipts)} 份受控回执及 {streams} 份输出文件，并复核 {sum(len(v['evidence']) for v in conflicts.values())} 项冲突证据的结论。未重新运行原题。")


def verify(args):
    check_manifest()
    baseline = keyed(read(FORMAL / "cases.jsonl"))
    cases = keyed(read(HANDOFF / "cases.jsonl"))
    formal = keyed(read(HERE / "formal.jsonl"))
    pending = keyed(read(HERE / "pending.jsonl"))
    conflicts = keyed(read(HERE / "conflicts.jsonl"))
    conf_text = json.load((HERE / "conflicts.zh.json").open(encoding="utf-8"))
    receipts = keyed(read(HERE / "receipts.jsonl"), "receipt")
    ledger = keyed(read(HERE / "ledger.zh.csv"), "编号")
    summary = json.load((HERE / "summary.json").open(encoding="utf-8"))
    check(formal == keyed(read(P110 / "formal.jsonl")) and {i: {k: v for k, v in x.items() if k not in ("stage", "conflict_category")} for i, x in pending.items()} == {i: {k: v for k, v in x.items() if k != "stage"} for i, x in keyed(read(P110 / "pending.jsonl")).items()}, "与 P5.110 的集合不一致")
    check(read(HERE / "requirements.csv") == read(P110 / "requirements.csv") and (HERE / "candidates.jsonl").read_bytes() == (P110 / "candidates.jsonl").read_bytes(), "配置或候选索引变化")
    check(len(formal) == 90 and len(pending) == 20 and set(conflicts) == set(pending) == set(conf_text), "90 与 20 的分区")
    check(not set(formal) & set(pending) and set(formal) | set(pending) == set(baseline) == set(cases) == set(ledger), "110 题范围")
    check(Counter(v["conflict_category"] for v in pending.values()) == Counter(CATS) and Counter(v["category"] for v in conflicts.values()) == Counter(CATS), "冲突分类计数")
    for i, v in conflicts.items():
        z = cases[i]
        check(v["conclusion"] == "interface_contract_conflict" and v["category"] == conf_text[i]["category"] and v["title"] == conf_text[i]["title"] and v["sound_fix"] == conf_text[i]["sound_fix"] and v["candidate"] == z["candidate"], i + " 冲突记录")
        check(v["test_usage"] and v["why_no_sound_fix_passes"] and v["disposition"], i + " 冲突说明缺失")
        check({e["binding"] for e in v["evidence"]} == {q["binding"] for q in read_suite(i)} and len(v["evidence"]) >= z["configurations"], i + " 证据覆盖")
        check(all(e["build_receipt"] in receipts and e.get("receipt", e["build_receipt"]) in receipts for e in v["evidence"]), i + " 证据回执索引")
        check(v["ordinary"]["dev"] in receipts and v["ordinary"]["release"] in receipts, i + " 普通回归回执")
        check(not any(r["result"] == "pass" for r in read(HERE / "requirements.csv") if r["a_id"] == i) or i == "A-046", i + " 不应有通过配置")
    for k, n in (("formal_cases", 90), ("conflict_cases", 20), ("formal_goals", 132), ("formal_configurations", 256), ("formal_groups", 84), ("conflict_goals", 34), ("conflict_configurations", 59), ("conflict_groups", 20)):
        check(summary[k] == n, "统计 " + k)
    check(summary["conflict_by_category"] == dict(sorted(CATS.items())) and summary["by_stage"] == {"P5.95": 76, "P5.109": 9, "P5.110": 5}, "统计分项")
    if args.controlled:
        check_controlled(args.controlled, receipts, conflicts)
    print("核对通过。正式 90 题（84 组、132 个目标、256 项配置），接口契约冲突 20 题（34 个目标、59 项配置），合计 110 题、315 项配置。")


def read_suite(i):
    t = {x["a_id"]: x for x in json.load((EX / "repair/P5.88/suite.json").open())["tasks"]}[i]
    return [g for g in t["requirements"] if g["kind"] == "target"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执、输出文件及冲突证据结论")
    try:
        verify(p.parse_args())
    except (ValueError, KeyError, TypeError, OSError, csv.Error) as exc:
        print("核对未通过", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
