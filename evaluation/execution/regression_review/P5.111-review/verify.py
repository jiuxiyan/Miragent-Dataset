"""Verify the P5.111 handoff against the public snapshot. No test programs are executed."""

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DATA = HERE / "evidence"
REVIEW = HERE.parent
ROOT = REVIEW.parents[2]
P111 = REVIEW / "P5.111"
MANIFEST = "d2f6e5d9a69cfd602b696d1ec52e8e0b259acdf59c15f9fcf855699d40bc4fc5"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".jsonl":
            return [json.loads(line) for line in stream]
        return list(csv.DictReader(stream))


def keyed(path, key="a_id"):
    data = rows(path)
    records = {row[key]: row for row in data}
    require(len(data) == len(records), f"重复记录 {path.name} {key}")
    return records


def verify_evidence():
    manifest = DATA / "SHA256SUMS.txt"
    require(digest(manifest) == MANIFEST, "复核快照的原摘要文件有变化")
    for line in manifest.read_text(encoding="utf-8").splitlines():
        wanted, name = line.split("  ", 1)
        require(digest(DATA / name) == wanted, f"复核文件有变化 {name}")
    for row in rows(DATA / "patches-43.csv"):
        path = REVIEW / row["stage"] / "maintainer" / (row["revision"] + ".patch")
        meta = json.loads(path.with_suffix(".json").read_bytes())
        require(
            digest(path) == row["patch"] == meta["patch"]
            and row["result_tree"] == meta["after"]
            and row["source"] == meta["archive"],
            f"候选摘要不符 {path.name}",
        )


def verify():
    verify_evidence()
    formal = keyed(P111 / "formal.jsonl")
    pending = keyed(P111 / "pending.jsonl")
    req = keyed(P111 / "requirements.csv", "binding")
    cases = keyed(DATA / "review-110.csv")
    work = keyed(DATA / "worklist-23.zh.csv", "编号")
    summary = json.loads((DATA / "counts.json").read_bytes())
    require(
        not formal.keys() & pending.keys() and formal.keys() | pending.keys() == cases.keys(),
        "快照分区不完整",
    )
    held = {i for i, x in work.items() if x["建议"] == "参考实现复核"}
    static = {i for i, x in work.items() if x["建议"] == "编译差分候选"}
    require(
        held == {"A-029", "A-033", "A-036"}
        and held <= formal.keys()
        and work.keys() == pending.keys() | held,
        "复核范围不一致",
    )
    require(
        static == {i for i, x in pending.items() if x["category"] == "compile"}
        and pending.keys() - static == {"A-022", "A-046", "A-093"},
        "候选分类不一致",
    )
    for name, ids in (
        ("all", cases),
        ("formal", formal),
        ("pending", pending),
        ("static_candidates", static),
    ):
        selected = [r for r in req.values() if r["a_id"] in ids]
        stats = dict(
            cases=len(ids),
            groups=len({cases[i]["group"] for i in ids}),
            goals=len({(r["a_id"], r["client"], r["selector"]) for r in selected}),
            configs=len(selected),
            results=dict(Counter(r["result"] for r in selected)),
        )
        require(stats == summary[name], f"数量不一致 {name}")
    for i, item in cases.items():
        current = formal.get(i) or pending[i]
        require(
            current["group"] == item["group"] and current["package"] == item["package"],
            f"编号或隔离组不一致 {i}",
        )
        if item["candidate_path"]:
            patch = ROOT / item["candidate_path"]
            expected = current["candidate"]["patch"] if i in formal else current["candidate"]
            require(digest(patch) == expected, f"补丁路径或摘要不符 {i}")

    first = keyed(REVIEW / "P5.105/configurations.csv", "binding")
    revised = keyed(REVIEW / "P5.107/configurations.csv", "binding")
    links = keyed(DATA / "build-links-33.csv", "binding")
    fixes = keyed(DATA / "fix-links-7.csv", "binding")
    require(links.keys() == {b for b, r in req.items() if r["status"] == "admitted"}, "运行索引不完整")
    require(fixes == {b: r for b, r in links.items() if r["issue"] == "wrong_revision"}, "修订差异不符")
    for b, row in links.items():
        i = row["a_id"]
        record = next(x for x in formal[i]["configurations"] if x["binding"] == b)
        require(
            row["run_receipt"] == req[b]["candidate_evidence"] == record["receipt"]
            and row["published_build"] == record["build_receipt"]
            and row["patch"] == formal[i]["candidate"]["patch"],
            f"运行与正式表不一致 {i}",
        )
        if b in fixes:
            before, after = first[b], revised[b]
            require(
                before["build_receipt"] == row["published_build"]
                and before["build"] == "reject"
                and after["build_receipt"] == row["observed_build"]
                and after["build"] == "pass"
                and after["receipt"] == row["run_receipt"]
                and after["patch"] == row["patch"]
                and after["revision"] == row["revision"] == "r1",
                f"纠正依据不一致 {i}",
            )
    require(
        Counter(r["a_id"] for r in fixes.values()) == {"A-065": 6, "A-090": 1}
        and len({r["observed_build"] for r in fixes.values()}) == 4,
        "纠正范围不一致",
    )
    checks = rows(DATA / "normal-40.csv")
    require(
        len(checks) == 40
        and len({(r["a_id"], r["control"], r["mode"]) for r in checks}) == 40
        and all(
            r["patch"] == formal[r["a_id"]]["candidate"]["patch"]
            and r["code"] == "0"
            and r["observation"] == "match"
            for r in checks
        ),
        "普通检查摘要不符",
    )
    print(
        f"公开记录核对通过。收录 {len(formal)}，待办 {len(pending)}，建议暂冻 {len(formal)-len(held)}，工作表 {len(work)}。"
    )
    print(
        f"核对 {len(req)} 项配置、{len(links)} 项新增运行、{len(fixes)} 条纠正依据和 {len(checks)} 项普通检查摘要。"
    )
    print("未读取私有回执，未重新运行原题。")


if __name__ == "__main__":
    try:
        verify()
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as err:
        print("校验失败", err, file=sys.stderr)
        sys.exit(1)
