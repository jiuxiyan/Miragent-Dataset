"""Read or verify the portable, non-executable Miragent A110 release. Standard library only."""

import argparse, csv, io, json, hashlib, re
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(__file__).resolve().parent
ALL_HASH = "60438f09171071caae24815760ac80dd7740732a1d85b6bf95c01d50a27e661c"
SCOPE = {"A-%03d" % i for i in range(1, 121) if i not in {2, 4, 28, 39, 40, 41, 75, 78, 82, 119}}
SELECTORS = ("all", "admitted", "pending", "recommended", "review")
REQUIRED = {
    "cases.jsonl",
    "catalog.json",
    "admitted.jsonl",
    "pending.jsonl",
    "recommended.jsonl",
    "all.zh.csv",
    "admitted.zh.csv",
    "pending.zh.csv",
    "recommended.zh.csv",
    "review.zh.csv",
    "coverage.csv",
    "coverage.json",
    "reader.py",
    "README.md",
    "index.html",
}


def ensure(ok, problem):
    if not ok:
        raise ValueError(problem)


def pairs(data):
    d = dict(data)
    ensure(len(d) == len(data), "重复键")
    return d


def parse(s):
    return json.loads(s, object_pairs_hook=pairs)


def stamp(a):
    return hashlib.sha256(
        json.dumps(a, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def raw(root, n):
    p = root / n
    ensure(
        p.resolve() == p and p.is_file() and p.stat().st_size < 16 * 1024 * 1024, "缺少文件或间接路径 " + n
    )
    return p.read_bytes()


def table(root, n):
    return list(csv.DictReader(io.StringIO(raw(root, n).decode("utf-8-sig"), newline="")))


def describe(items):
    return dict(
        cases=len(items),
        packages=len({r["package"] for r in items}),
        groups=len({r["group"] for r in items}),
        goals=sum(r["target_count"] for r in items),
        configurations=sum(r["configuration_count"] for r in items),
        conclusion=dict(Counter(r["reason"] for r in items)),
        normal=dict(Counter(r["reference_ordinary"] for r in items)),
        contents=stamp(items),
        selection=stamp([r["a_id"] for r in items]),
    )


def selections(rows):
    ids = [r["a_id"] for r in rows]
    ensure(ids == sorted(SCOPE), "原编号变化、顺序错误或重复")
    ensure(len({r["contract"] for r in rows}) == len(rows), "重复合同")
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r["a_id"])
    parts = {k: [] for k in SELECTORS}
    for r in rows:
        ensure(r["peers"] == groups[r["group"]], "隔离组不一致")
        ensure(r["level"] in {"paired", "original_only", "archived_summary"}, "未知证据级别")
        for k in (
            "original_archive",
            "reference_archive",
            "original_tree",
            "reference_tree",
            "contract",
            "evidence",
        ):
            ensure(re.fullmatch("[a-f0-9]{64}", r[k]), "无效摘要")
        ensure(
            r["original_tree"] != r["reference_tree"]
            and r["original_archive"] != r["reference_archive"]
            and 0 < r["target_count"] <= r["configuration_count"]
            and r["new_target_runs"] == 0,
            "版本或配置异常",
        )
        ensure(
            r["original_ub_supported"] is (r["level"] != "archived_summary")
            and r["paired_reference_pass"] is (r["level"] == "paired"),
            "双端证据错误",
        )
        supported = r["original_ub_supported"] and r["paired_reference_pass"]
        ensure(r["admitted_historical"] is supported and (r["reason"] == "ok") == supported, "历史准入错误")
        state = r["reference_ordinary"]
        ensure(state in ("matched", "profile_flag", "diagnostic_hold"), "未知参考端状态")
        ensure(r["recommended"] is (supported and state != "diagnostic_hold"), "普通功能与建议集不一致")
        parts["all"].append(r)
        parts["admitted" if supported else "pending"].append(r)
        if r["recommended"]:
            parts["recommended"].append(r)
        if state == "diagnostic_hold":
            parts["review"].append(r)
    ensure(stamp(rows) == ALL_HASH, "台账内容变化")
    return parts


def verify(root=ROOT):
    root = Path(root).resolve()
    listed = {}
    for line in raw(root, "SHA256SUMS.txt").decode().splitlines():
        h, n = line.split("  ")
        ensure(
            n in REQUIRED and n not in listed and hashlib.sha256(raw(root, n)).hexdigest() == h,
            "摘要错误 " + n,
        )
        listed[n] = h
    ensure(set(listed) == REQUIRED, "缺少摘要")
    catalog = parse(raw(root, "catalog.json"))
    ensure(
        catalog["schema"] == "miragent-a110-reference-v1"
        and catalog["new_original_target_runs"] == 0
        and catalog["new_reference_target_runs"] == 0
        and catalog["method_runs"] == 0,
        "口径有误",
    )
    rows = [parse(b) for b in raw(root, "cases.jsonl").splitlines()]
    parts = selections(rows)
    ensure(
        sum(r["original_ub_supported"] for r in rows) == catalog["historical_original_supported"],
        "原版计数不一致",
    )
    ensure(catalog["subsets"] == {k: describe(v) for k, v in parts.items()}, "汇总不一致")
    for k, v in parts.items():
        if k not in ("all", "review"):
            ensure([parse(b) for b in raw(root, k + ".jsonl").splitlines()] == v, "子集变动 " + k)
        t = table(root, k + ".zh.csv")
        ensure(len(t) == len(v), "中文表行数不一致")
        for r, d in zip(v, t):
            ensure(
                (
                    r["a_id"],
                    r["group"],
                    r["package"],
                    r["original_version"],
                    r["reference_version"],
                    r["evidence"],
                    r["note"],
                    r["action"],
                )
                == (
                    d["原编号"],
                    d["隔离组"],
                    d["包名"],
                    d["原版"],
                    d["参考版"],
                    d["证据摘要"],
                    d["逐题依据"],
                    d["处置"],
                ),
                "中文字段不一致",
            )
            ensure(
                d["建议使用"] == ("是" if r["recommended"] else "否")
                and d["历史双端准入"] == ("是" if r["admitted_historical"] else "否"),
                "中文计数不一致",
            )
    coverage = table(root, "coverage.csv")
    stats = parse(raw(root, "coverage.json"))
    ensure(
        len(coverage) == len(rows)
        and all(
            t["a_id"] == r["a_id"] and int(t["goals"]) == int(t["exact_source_found"]) == r["target_count"]
            for t, r in zip(coverage, rows)
        ),
        "源文件覆盖差异",
    )
    ensure(
        stats["unique_inputs"] == stats["unique_matched_inputs"] == 163
        and stats["counts"]["goals"] == sum(r["target_count"] for r in rows),
        "覆盖合计差异",
    )
    return parts


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("verify", "show", "list"), nargs="?", default="verify")
    p.add_argument("id", nargs="?")
    p.add_argument("--subset", choices=SELECTORS, default="all")
    a = p.parse_args()
    parts = verify()
    if a.command == "show":
        if a.id not in SCOPE:
            p.error("请指定运行题原编号")
        print(json.dumps(next(v for v in parts["all"] if v["a_id"] == a.id), ensure_ascii=False, indent=2))
    elif a.command == "list":
        print("\n".join(v["a_id"] for v in parts[a.subset]))
    else:
        print(json.dumps({k: len(v) for k, v in parts.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
