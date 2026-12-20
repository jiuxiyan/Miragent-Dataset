"""Read-only checks for A110. Does not build crates, run test programs or issue a score."""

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
PATCHES = HERE / "maintainer"
DIGEST = re.compile(r"[a-f0-9]{64}")
REVIEW_FIRST = {"A-001", "A-008", "A-013", "A-016", "A-025", "A-065", "A-090", "A-094", "A-102"}
REVISED = {"A-019", "A-065", "A-090", "A-093"}
PAIRED = {"A-008", "A-016", "A-046"}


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
            return [json.loads(v) for v in f]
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
        {
            "cases.jsonl",
            "queue-34.csv",
            "candidates.jsonl",
            "requirements.csv",
            "receipts.jsonl",
            "verify.py",
            "README.md",
            "PROMPT.md",
        }
        <= entries.keys(),
        "缺少交接文件",
    )
    check(
        entries.get("../../feasibility/P5.95/cases.jsonl")
        == "cd46881249dc97e42d555dd61e408ce680562c1559e022ae11d446a616475c6b",
        "P5.95 基线变化",
    )
    check(
        entries.get("../../repair/P5.88/suite.json")
        == "2a123ad7fa2e20b7e33310fd16e854ee3baeea1c8d0598c7452f708b1e520047",
        "任务协议变化",
    )


def verify_candidates(candidates, pending, required):
    present = PATCHES.exists()
    check(not required or present, "需要包含补丁的维护分支")
    expected = {(i, "r0") for i in pending} | {(i, "r1") for i in REVISED}
    versions = {(c["a_id"], c["revision"]): c for c in candidates}
    check(len(versions) == len(candidates) and set(versions) == expected, "补丁范围")
    check(
        Counter(c["a_id"] for c in candidates if c["primary"]) == {i: 1 for i in pending},
        "每个待办应有且只有一个选用版本",
    )
    if present:
        for ext in ("patch", "json"):
            check(
                {p.name for p in PATCHES.glob("*." + ext)} == {f"{i}-{r}.{ext}" for i, r in versions},
                "补丁文件清单 " + ext,
            )
        for (i, r), v in versions.items():
            stem = i + "-" + r
            p = PATCHES / (stem + ".patch")
            m = PATCHES / (stem + ".json")
            check(
                not p.is_symlink()
                and not m.is_symlink()
                and digest(p) == v["patch"]
                and digest(m) == v["spec"],
                stem + " 补丁或来源记录",
            )
            meta = read(m)
            check(
                meta["a_id"] == i
                and meta["patch"] == v["patch"]
                and meta["after"] == v["tree"]
                and meta["archive"] == v["source"]
                and sorted(meta["files"]) == v["files"],
                stem + " 版本不符",
            )
            paths = [
                line[6:].decode("utf-8")
                for line in p.read_bytes().splitlines()
                if line.startswith(b"+++ b/")
            ]
            check(
                paths == v["files"]
                and all(
                    f.startswith("src/")
                    and f.endswith(".rs")
                    and not set(f.split("/")) & {"", "..", "tests", "test"}
                    for f in paths
                ),
                stem + " 变更范围",
            )
    return versions


def check_private(path, receipts):
    root = path.expanduser().resolve()
    folder = root / "reference-verification"
    previous = root / "reference-fixes"
    check(folder.is_dir() and previous.is_dir(), "受控材料根目录不完整")
    paths = {}
    for name in ("result.json", "outcome.json"):
        for p in folder.rglob(name):
            if not p.is_symlink() and folder in p.resolve().parents:
                paths[digest(p)] = p
    for group in ("receipts", "superseded"):
        for p in (previous / group).rglob("outcome.json"):
            if not p.is_symlink() and previous in p.resolve().parents:
                paths[digest(p)] = p
    streams = 0
    for h, info in receipts.items():
        check(h in paths, "缺少回执 " + h)
        p = paths[h]
        r = read(p)
        check(r["a_id"] == info["a_id"], "回执编号错误")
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
    formal = keyed(read(FORMAL / "admitted.jsonl"))
    todo = keyed(read(FORMAL / "pending.jsonl"))
    full = keyed(read(HERE / "cases.jsonl"))
    queue = keyed(read(HERE / "queue-34.csv"), "编号")
    tasks = keyed(read(EX / "repair/P5.88/suite.json")["tasks"])
    raw = keyed(read(EX / "repair/P5.89/cases.jsonl"))
    check(
        len(raw) == 120
        and Counter(z["track"] for z in raw.values()) == {"runtime": 110, "compile": 4, "missing": 6},
        "120 题分轨",
    )
    check(
        set(full) == set(baseline) == set(tasks) == {k for k, v in raw.items() if v["track"] == "runtime"},
        "运行题范围",
    )
    check(
        len(formal) == 76
        and len(todo) == 34
        and not set(formal) & set(todo)
        and {**formal, **todo} == baseline
        and set(queue) == set(todo),
        "76 与 34 的分区",
    )
    check(
        Counter(r["category"] for r in full.values())
        == {"baseline": 76, "review": 9, "compile": 18, "abort": 6, "diagnostic": 1},
        "办理分类",
    )
    check({i for i, v in full.items() if v["category"] == "review"} == REVIEW_FIRST, "优先复核范围")
    check(
        {i for i, v in formal.items() if not v["recommended"]} == {"A-050", "A-104", "A-108"},
        "独立复核标记",
    )
    configs = keyed(read(HERE / "requirements.csv"), "binding")
    first = keyed(read(REVIEW / "P5.105/configurations.csv"), "binding")
    paired = keyed(read(REVIEW / "P5.106/paired.csv"), "binding")
    revised = keyed(read(REVIEW / "P5.107/configurations.csv"), "binding")
    checks0 = keyed(read(EX / "reference_fixes/P5.101/checks.jsonl"))
    checks1 = keyed(read(REVIEW / "P5.107/revisions.jsonl"))
    versions = verify_candidates(read(HERE / "candidates.jsonl"), todo, args.require_patches)
    receipts = keyed(read(HERE / "receipts.jsonl"), "receipt")
    check(
        Counter(r["kind"] for r in receipts.values())
        == {"observation": 121, "build": 60, "ordinary": 9, "earlier_control": 73},
        "回执范围",
    )

    def receipt(i, h, kind):
        check(
            h in receipts and receipts[h]["kind"] == kind and receipts[h]["a_id"] == i,
            "回执不匹配 " + i + " " + kind,
        )

    for i in todo:
        ref = checks0[i]
        candidate = versions[i, "r0"]
        check(
            candidate["patch"] == ref["patch"]
            and candidate["tree"] == ref["result_tree"]
            and candidate["spec"] == ref["spec"],
            "首版补丁 " + i,
        )
        for h in [ref["dev"], ref["release"], *ref["other_runs"].values()]:
            receipt(i, h, "earlier_control")
        if i in REVISED:
            ref = checks1[i]
            candidate = versions[i, "r1"]
            check(
                candidate["patch"] == ref["patch"]
                and candidate["tree"] == ref["tree"]
                and candidate["spec"] == ref["spec"],
                "后续补丁 " + i,
            )
            for key in ("ordinary_dev", "ordinary_release", "ordinary_miri_legacy"):
                if ref[key]:
                    receipt(i, ref[key], "ordinary")
    check(len(configs) == 315 and len(first) == 92 and len(paired) == 10 and len(revised) == 10, "配置覆盖")
    for matrix, scope in ((first, todo), (paired, PAIRED), (revised, REVISED)):
        check(set(matrix) == {b for b, z in configs.items() if z["a_id"] in scope}, "阶段记录不完整")
        for b, z in matrix.items():
            i = z["a_id"]
            check(
                all(z[k] == configs[b][k] for k in ("a_id", "client", "selector", "profile")),
                i + " 原目标错配",
            )
            v = versions[i, "r1" if matrix is revised else "r0"]
            check(z["patch"] == v["patch"] and z["result_tree"] == v["tree"], i + " 修订错配")
            if matrix is paired:
                check(
                    z["original"] == "diagnostic"
                    and z["original_tree"] == tasks[i]["old"]
                    and z["patched"] in ("pass", "panic"),
                    i + " 原版配对",
                )
                for name in ("first_receipt", "original_receipt", "patched_receipt"):
                    receipt(i, z[name], "observation")
            else:
                receipt(i, z["build_receipt"], "build")
                if z["observed"] == "compile_blocked":
                    check(not z["receipt"] and not z["exit_code"], "构建拒绝误作运行")
                else:
                    receipt(i, z["receipt"], "observation")
                    check((z["exit_code"] == "0") == (z["observed"] == "pass"), "进程状态不符")
                if z.get("initial_receipt"):
                    receipt(i, z["initial_receipt"], "observation")
    for (i, revision), v in versions.items():
        matrix = revised if revision == "r1" else first
        observed = Counter(z["observed"] for z in matrix.values() if z["a_id"] == i)
        check(v["outcomes"] == observed and v["source"] == baseline[i]["original_archive"], i + " 候选覆盖")
    seen = set()
    unique_clients = set()
    for i, z in full.items():
        a = baseline[i]
        task = tasks[i]
        check(
            a["admitted_historical"] == z["baseline"] == (i in formal)
            and a["recommended"] == z["recommended"],
            i + " 冻结状态变化",
        )
        check(
            z["group"] == task["group"] == a["group"]
            and z["contract"] == task["id"] == a["contract"]
            and task["old"] == a["original_tree"]
            and task["reference"] == a["reference_tree"],
            i + " 任务绑定",
        )
        check(
            z["package"] == a["package"]
            and z["original_version"] == a["original_version"]
            and z["reference_version"] == a["reference_version"],
            i + " 版本变化",
        )
        archive = ROOT / z["source_archive"]
        check(
            archive.parent == ROOT / "Miragent-A120/cases" / i / "source"
            and archive.suffix == ".crate"
            and not archive.is_symlink()
            and digest(archive) == a["original_archive"] == z["source_sha256"],
            i + " 原包不符",
        )
        bindings = [d["binding"] for d in task["requirements"] if d["kind"] == "target"]
        check(
            len(bindings) == a["configuration_count"] == z["configurations"]
            and sum(d["kind"] == "semantic" for d in task["requirements"]) == 1,
            i + " 任务配置",
        )
        goals = set()
        passed = 0
        results = Counter()
        for b in bindings:
            u = configs[b]
            check(b not in seen and u["a_id"] == i and u["contract"] == z["contract"], i + " 重复或越界")
            seen.add(b)
            unique_clients.add(u["client"])
            goals.add((u["client"], u["selector"]))
            check(
                all(DIGEST.fullmatch(u[k]) for k in ("binding", "client", "selector", "old_evidence")),
                i + " 摘要格式",
            )
            check(
                u["old_evidence"] == (paired[b]["original_receipt"] if i in PAIRED else a["evidence"])
                and z["old_ub_evidence"] == ("P5.106" if i in PAIRED else "P5.95"),
                i + " 旧端记录",
            )
            if i in formal:
                check(
                    not z["candidate"]
                    and z["category"] == "baseline"
                    and a["original_ub_supported"]
                    and a["paired_reference_pass"]
                    and not u["revision"]
                    and not u["candidate_result"],
                    i + " 正式基线",
                )
                continue
            c = z["candidate"]
            rev = c["revision"]
            v = versions[i, rev]
            rec = revised[b] if rev == "r1" else paired[b] if i == "A-008" else first[b]
            result = rec.get("observed", rec.get("patched"))
            check(
                u["revision"] == rev
                and v["primary"]
                and v["patch"] == c["patch"]
                and v["tree"] == c["result_tree"]
                and u["candidate_evidence"] == rec.get("receipt", rec.get("patched_receipt"))
                and u["environment"] == rec["environment"]
                and u["candidate_result"] == result,
                i + " 候选记录",
            )
            passed += result == "pass"
            results[result] += 1
        check(len(goals) == z["goals"] == a["target_count"], i + " 目标数量")
        if i in todo:
            line = queue[i]
            required = {"compile": "build", "abort": "panic", "diagnostic": "diagnostic", "review": "pass"}
            check(
                results[required[z["category"]]] > 0 and c["revision"] == line["选用修订"], i + " 分类不符"
            )
            check(
                results == v["outcomes"]
                and passed == c["passed"] == int(line["配置通过"])
                and int(line["所需配置"]) == len(bindings)
                and c["patch"] == line["候选补丁SHA256"]
                and line["处理建议"] == z["suggestion"],
                i + " 待办内容",
            )
            check((passed == len(bindings)) == (z["category"] == "review"), i + " 全配置判定")
    check(
        seen == set(configs)
        and len(unique_clients) == 163
        and sum(z["goals"] for z in full.values()) == 166
        and len({z["group"] for z in full.values()}) == 102,
        "范围统计",
    )
    print("核对通过。110 题，102 组，166 个目标，315 项配置，110 个原包。")
    print(
        "冻结正式基线 76，待办 34。其中 9 题候选全项通过待复核，18 题编译拒绝，6 题运行中止，1 题仍有诊断。"
    )
    print(
        "维护分支的 38 份补丁及来源记录均已核对。" if PATCHES.is_dir() else "当前是清单版，只核对补丁索引。"
    )
    if args.controlled:
        check_private(args.controlled, receipts)
    if args.case:
        check(args.case in full, "不属于运行题集 " + args.case)
        print(json.dumps(full[args.case], ensure_ascii=False, indent=2))
        for v in configs.values():
            if v["a_id"] == args.case:
                print(v["profile"], v["binding"], v["candidate_result"] or "历史准入")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执及输出文件")
    p.add_argument("--require-patches", action="store_true", help="缺少维护分支的补丁时报告失败")
    p.add_argument("--case", help="检查全量后查看单题，如 A-008")
    try:
        verify(p.parse_args())
    except (ValueError, KeyError, TypeError, OSError, csv.Error) as exc:
        print("核对未通过", exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
