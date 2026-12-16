"""Read-only checks for the P5.110 formal set. Does not build crates, run test programs or issue a score."""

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
PREV = REVIEW / "P5.109"
DIGEST = re.compile(r"[a-f0-9]{64}")
ENV = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
STAGE = "P5.110"
NEW_ADMIT = {"A-019": "r2", "A-029": "r1", "A-033": "r2", "A-036": "r1", "A-052": "r1"}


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
    check({"admitted.jsonl", "candidates.jsonl", "formal.jsonl", "ledger.zh.csv", "pending.jsonl", "receipts.jsonl", "requirements.csv", "verify.py", "README.md"} <= entries.keys(), "缺少版本文件")
    for i, rev in NEW_ADMIT.items():
        check(f"maintainer/{i}-{rev}.patch" in entries and f"maintainer/{i}-{rev}.json" in entries, "缺少补丁 " + i)
    check(entries.get("../P5.109/formal.jsonl") == "1f3d0a99a4a1a4a5" or "../P5.109/formal.jsonl" in entries, "缺少上一版索引")
    return entries


def check_controlled(root, receipts):
    folder = root.expanduser().resolve()
    check(folder.is_dir(), "受控根目录不存在")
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
    for h, info in receipts.items():
        check(h in paths, "缺少回执 " + h[:12])
        p = paths[h]
        r = read(p)
        check(r["a_id"] == info["a_id"], "回执编号错误 " + info["a_id"])
        parts = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]}
        for label, z in parts.items():
            check(re.fullmatch("[A-Za-z0-9_-]+", label), "非法日志键")
            for ext in ("stdout", "stderr"):
                log = p.with_name(label + "." + ext)
                check(not log.is_symlink() and digest(log) == z[ext], r["a_id"] + " 日志摘要不符 " + label)
                streams += 1
        if info.get("path", "").startswith("a110-admission/"):
            check(p.relative_to(folder).as_posix() == info["path"], "回执位置不符 " + info["a_id"])
            if p.name == "result.json" and "result" in r:
                check(r["result"]["status"] == "pass" and r["result"]["code"] == 0 and r["environment"] == ENV, "新运行回执 " + info["a_id"])
            elif p.name == "result.json":
                check(r["status"] == "pass", "新构建回执 " + info["a_id"])
            else:
                check(r["native"] == "match" and r["miri"] == "match" and all(z["code"] == 0 for z in r["logs"].values()), "普通回归回执 " + info["a_id"])
    print(f"已核对 {len(receipts)} 份受控回执及 {streams} 份输出文件。未重新运行原题。")


def verify(args):
    check_manifest()
    baseline = keyed(read(FORMAL / "cases.jsonl"))
    formal95 = keyed(read(FORMAL / "admitted.jsonl"))
    cases = keyed(read(HANDOFF / "cases.jsonl"))
    prev_formal = keyed(read(PREV / "formal.jsonl"))
    prev_pending = keyed(read(PREV / "pending.jsonl"))
    prev_req = keyed(read(PREV / "requirements.csv"), "binding")
    formal = keyed(read(HERE / "formal.jsonl"))
    pending = keyed(read(HERE / "pending.jsonl"))
    admitted = keyed(read(HERE / "admitted.jsonl"))
    configs = keyed(read(HERE / "requirements.csv"), "binding")
    receipts = keyed(read(HERE / "receipts.jsonl"), "receipt")
    cands = keyed(read(HERE / "candidates.jsonl"))
    ledger = keyed(read(HERE / "ledger.zh.csv"), "编号")
    suite = keyed(read(EX / "repair/P5.88/suite.json")["tasks"])
    check(len(formal) == 90 and len(pending) == 20 and len(admitted) == 5, "90 与 20 的分区")
    check(set(formal) == set(prev_formal) | set(NEW_ADMIT) and all(formal[i] == prev_formal[i] for i in prev_formal), "P5.109 正式集原样保留")
    check({i: {k: x for k, x in v.items() if k != "stage"} for i, v in formal.items() if v.get("stage") == "P5.95"} == formal95, "P5.95 基线变化")
    check(set(pending) == set(prev_pending) - set(NEW_ADMIT), "待办范围")
    check(not set(formal) & set(pending) and set(formal) | set(pending) == set(baseline) == set(cases) == set(ledger), "110 题范围")
    check(Counter(r["status"] for r in configs.values()) == {"baseline": 223, "admitted": 33, "pending": 59}, "配置状态计数")
    for b, u in configs.items():
        r = prev_req[b]
        check(all(u[k] == r[k] for k in ("a_id", "group", "contract", "client", "selector", "profile", "old_evidence")), b[:12] + " 配置错配")
        i = u["a_id"]
        if i in NEW_ADMIT:
            check(u["status"] == "admitted" and u["result"] == "pass" and u["revision"] == NEW_ADMIT[i] and u["candidate_evidence"] in receipts, i + " 新准入配置")
        else:
            check(all(u[k] == r[k] for k in ("status", "revision", "result", "candidate_evidence", "environment")), i + " 配置变化")
    check(len(prev_req) == 315 and set(configs) == set(prev_req), "配置覆盖")
    for i, v in admitted.items():
        z, t, c = cases[i], suite[i], v["candidate"]
        bindings = [d["binding"] for d in t["requirements"] if d["kind"] == "target"]
        check(v["stage"] == STAGE and v["conclusion"] == "admitted" and c["revision"] == NEW_ADMIT[i], i + " 准入记录")
        check(v["contract"] == t["id"] == z["contract"] and v["original_tree"] == t["old"] and v["original_archive"] == z["source_sha256"], i + " 任务绑定")
        archive = ROOT / "Miragent-A120/cases" / i / "source" / (z["package"] + "-" + z["original_version"] + ".crate")
        check(archive.is_file() and not archive.is_symlink() and digest(archive) == z["source_sha256"], i + " 原包不符")
        check(c["patch"] != z["candidate"]["patch"] and {r["binding"] for r in v["configurations"]} == set(bindings) and len(bindings) == z["configurations"], i + " 新修订与配置")
        check(all(r["result"] == "pass" and r["exit_code"] == "0" for r in v["configurations"]), i + " 全配置通过")
        for r in v["configurations"]:
            u = configs[r["binding"]]
            check(u["result"] == "pass" and u["candidate_evidence"] == r["receipt"] and u["old_evidence"] == prev_req[r["binding"]]["old_evidence"], i + " 回执关联")
            check(receipts[r["receipt"]]["kind"] == "observation" and receipts[r["receipt"]]["path"].startswith("a110-admission/" + STAGE + "/pinned/"), i + " 观察回执")
            check(receipts[r["build_receipt"]]["kind"] == "build", i + " 构建回执")
        check(receipts[v["ordinary"]["dev"]]["kind"] == "ordinary" and receipts[v["ordinary"]["release"]]["kind"] == "ordinary", i + " 普通回归回执")
        k = cands[i]
        p, m = HERE / "maintainer" / (i + "-" + c["revision"] + ".patch"), HERE / "maintainer" / (i + "-" + c["revision"] + ".json")
        check(k["a_id"] == i and k["patch"] == c["patch"] == digest(p) and k["spec"] == c["spec"] == digest(m) and k["tree"] == c["result_tree"], i + " 补丁摘要")
        meta = read(m)
        check(meta["a_id"] == i and meta["before"] == t["old"] and meta["after"] == c["result_tree"] and meta["archive"] == z["source_sha256"] and sorted(meta["files"]) == c["files"], i + " 补丁来源")
        paths = sorted(line[6:].decode("utf-8") for line in p.read_bytes().splitlines() if line.startswith(b"+++ b/"))
        check(paths == sorted(c["files"]) and all(f.startswith("src/") and f.endswith(".rs") and not set(f.split("/")) & {"tests", "test", ".."} for f in paths), i + " 变更范围")
        check(not re.search(rb"(?i)(/Users/|/private/tmp/|/home/|MIRIFLAGS|RUSTFLAGS|cargo miri)", p.read_bytes()), i + " 补丁内容")
    check(set(cands) == {i for i, v in cases.items() if not v["baseline"]} and all(cands[i]["revision"] == rev for i, rev in NEW_ADMIT.items()), "候选索引范围")
    for i, v in pending.items():
        check(v["passed"] < v["required"], i + " 待办内容")
    if args.controlled:
        check_controlled(args.controlled, receipts)
    print("核对通过。正式 90 题（P5.95 基线 76，P5.109 新增 9，P5.110 新增 5），待办 20 题，合计 110 题、315 项配置。")
    print("新增 5 题的构建、解释器运行与普通回归回执位于受控根目录 a110-admission/P5.110。")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执及输出文件")
    try:
        verify(p.parse_args())
    except (ValueError, KeyError, TypeError, OSError, csv.Error) as exc:
        print("核对未通过", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
