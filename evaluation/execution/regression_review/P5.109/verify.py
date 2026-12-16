"""Read-only checks for the P5.109 formal set. Does not build crates, run test programs or issue a score."""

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
PATCHES = HANDOFF / "maintainer"
DIGEST = re.compile(r"[a-f0-9]{64}")
STAGE = "P5.109"
LABELS = {"baseline": "正式基线", "admitted": "正式准入", "pending": "待办"}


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
        check(
            relative not in entries and EX in path.parents and DIGEST.fullmatch(h) and digest(path) == h,
            "文件摘要不符 " + relative,
        )
        entries[relative] = h
    check(
        {"admitted.jsonl", "candidates.jsonl", "formal.jsonl", "ledger.zh.csv", "pending.jsonl", "receipts.jsonl", "requirements.csv", "verify.py", "README.md"}
        <= entries.keys(),
        "缺少版本文件",
    )
    check(entries.get("../P5.108/cases.jsonl") == "82bdb1cf463dd074ae655e0eda8ef0b4aee3846aa9df14a6eb76085c8af416db", "P5.108 快照变化")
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
    print(f"已核对 {len(receipts)} 份受控回执及 {streams} 份输出文件。未重新运行原题。")


def verify(args):
    check_manifest()
    baseline = keyed(read(FORMAL / "cases.jsonl"))
    formal95 = keyed(read(FORMAL / "admitted.jsonl"))
    cases = keyed(read(HANDOFF / "cases.jsonl"))
    req108 = keyed(read(HANDOFF / "requirements.csv"), "binding")
    rec108 = {r["receipt"]: r for r in read(HANDOFF / "receipts.jsonl")}
    admitted = keyed(read(HERE / "admitted.jsonl"))
    formal = keyed(read(HERE / "formal.jsonl"))
    pending = keyed(read(HERE / "pending.jsonl"))
    configs = keyed(read(HERE / "requirements.csv"), "binding")
    receipts = keyed(read(HERE / "receipts.jsonl"), "receipt")
    cands = keyed(read(HERE / "candidates.jsonl"))
    ledger = keyed(read(HERE / "ledger.zh.csv"), "编号")
    suite = keyed(read(EX / "repair/P5.88/suite.json")["tasks"])
    check(len(formal) == 85 and len(pending) == 25 and len(admitted) == 9, "85 与 25 的分区")
    check(not set(formal) & set(pending) and set(formal) | set(pending) == set(baseline) == set(cases) == set(ledger), "110 题范围")
    check({i: {k: x for k, x in v.items() if k != "stage"} for i, v in formal.items() if v.get("stage") == "P5.95"} == formal95, "P5.95 基线变化")
    check({i for i, v in formal.items() if v.get("stage") == STAGE} == set(admitted), "新增准入范围")
    check(set(pending) == {i for i, v in cases.items() if not v["baseline"]} - set(admitted), "待办范围")
    check(Counter(r["status"] for r in configs.values()) == {"baseline": 223, "admitted": 23, "pending": 69}, "配置状态计数")
    seen = set()
    for i, z in cases.items():
        t = suite[i]
        bindings = [d["binding"] for d in t["requirements"] if d["kind"] == "target"]
        check(len(bindings) == z["configurations"] and len({(configs[b]["client"], configs[b]["selector"]) for b in bindings}) == z["goals"], i + " 任务配置")
        check(ledger[i]["包名"] == z["package"] and ledger[i]["隔离组"] == z["group"], i + " 台账身份")
        for b in bindings:
            u, r = configs[b], req108[b]
            check(b not in seen and u["a_id"] == i and u["contract"] == z["contract"], i + " 重复或越界")
            seen.add(b)
            check(all(u[k] == r[k] for k in ("client", "selector", "profile", "old_evidence")), i + " 原目标错配")
            expected = "baseline" if z["baseline"] else "admitted" if i in admitted else "pending"
            check(u["status"] == expected, i + " 配置状态")
            if not z["baseline"]:
                check(u["revision"] == r["revision"] and u["result"] == r["candidate_result"] and u["candidate_evidence"] == r["candidate_evidence"] and u["environment"] == r["environment"], i + " 候选记录")
    check(seen == set(configs) and len(req108) == 315, "配置覆盖")
    for i, v in admitted.items():
        z = cases[i]
        c = v["candidate"]
        check(v["stage"] == STAGE and v["conclusion"] == "admitted" and c["revision"] == z["candidate"]["revision"] and c["patch"] == z["candidate"]["patch"] and c["result_tree"] == z["candidate"]["result_tree"], i + " 准入候选")
        check(v["original_archive"] == z["source_sha256"] and v["contract"] == z["contract"] == suite[i]["id"] and v["original_tree"] == suite[i]["old"], i + " 任务绑定")
        archive = ROOT / "Miragent-A120/cases" / i / "source" / (z["package"] + "-" + z["original_version"] + ".crate")
        check(archive.is_file() and not archive.is_symlink() and digest(archive) == z["source_sha256"], i + " 原包不符")
        check(len(v["configurations"]) == z["configurations"] and all(r["result"] == "pass" and r["exit_code"] == "0" for r in v["configurations"]), i + " 全配置通过")
        for r in v["configurations"]:
            u = configs[r["binding"]]
            check(u["result"] == "pass" and u["candidate_evidence"] == r["receipt"] == req108[r["binding"]]["candidate_evidence"], i + " 回执关联")
            check(r["receipt"] in receipts and receipts[r["receipt"]]["kind"] == "observation", i + " 观察回执")
            check(r["build_receipt"] and rec108.get(r["build_receipt"], {}).get("kind") == "build", i + " 构建回执")
        check(v["ordinary"]["dev"] in receipts and v["ordinary"]["release"] in receipts, i + " 普通回归回执")
        k = cands[i]
        check(k["a_id"] == i and k["patch"] == c["patch"] and k["tree"] == c["result_tree"] and k["outcomes"] == {"pass": z["configurations"]}, i + " 候选索引")
        if PATCHES.is_dir():
            p = PATCHES / (i + "-" + c["revision"] + ".patch")
            m = PATCHES / (i + "-" + c["revision"] + ".json")
            check(digest(p) == c["patch"] and digest(m) == c["spec"], i + " 补丁摘要")
            meta = read(m)
            check(meta["a_id"] == i and meta["after"] == c["result_tree"] and sorted(meta["files"]) == c["files"], i + " 补丁来源")
            paths = [line[6:].decode("utf-8") for line in p.read_bytes().splitlines() if line.startswith(b"+++ b/")]
            check(paths == c["files"] and all(f.startswith("src/") and f.endswith(".rs") and not set(f.split("/")) & {"tests", "test", ".."} for f in paths), i + " 变更范围")
    check({k["a_id"] for k in cands.values()} == {i for i, v in cases.items() if not v["baseline"]}, "候选索引范围")
    for i, v in pending.items():
        z = cases[i]
        check(v["category"] == z["category"] and v["candidate"] == z["candidate"]["patch"] and v["required"] == z["configurations"] and v["passed"] < v["required"], i + " 待办内容")
    if args.controlled:
        check_controlled(args.controlled, receipts)
    print("核对通过。正式 85 题（P5.95 基线 76，P5.109 新增 9），待办 25 题，合计 110 题、315 项配置。")
    print("本版未重新执行原题。新增 9 题沿用 P5.105–P5.107 的受控回执。")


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
