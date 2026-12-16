"""Read the public case ledger and independently recount trusted score reports using only the standard library."""

from pathlib import Path
from collections import Counter, defaultdict
import argparse, csv, hashlib, io, json, math, re

BASE = Path(__file__).resolve().parent
CATALOG = "0b07149e779f2569881a8951f246e244d31a9d01d9890bf39700358679ce2302"
CSV = "40afab7a2016d5f29b1bc46d72e21c7b4123cfa5c5acfb87842b6e4691acea62"


def demand(value, note):
    if not value:
        raise ValueError(note)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pin(value):
    return digest(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode()
    )


def pairs(data):
    raw = dict(data)
    demand(len(raw) == len(data), "重复的 JSON 字段")
    return raw


def parse(b):
    def bad(_):
        raise ValueError("不支持非有限数")

    return json.loads(b, object_pairs_hook=pairs, parse_constant=bad)


def keyed(rows, key="a_id"):
    out = {q[key]: q for q in rows}
    demand(len(rows) == len(out), "重复编号")
    return out


def eq(a, b):
    demand(pin(a) == pin(b), "内容与冻结值不一致")


def verify():
    b = (BASE / "catalog.json").read_bytes()
    eq(digest(b), CATALOG)
    meta = parse(b)
    source = (BASE / "cases.jsonl").read_bytes()
    eq(digest(source), meta["register"])
    csv_bytes = (BASE / "status.zh.csv").read_bytes()
    eq(digest(csv_bytes), CSV)
    items = keyed([parse(x) for x in source.splitlines()])
    rows = list(csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"))))
    eq([r["原编号"] for r in rows], list(items))
    eq(list(items), [f"A-{j:03}" for j in range(1, 121)])
    eq(dict(Counter(q["evidence"] for q in items.values())), meta["levels"])
    for r in rows:
        q = items[r["原编号"]]
        eq(
            [r[k] for k in ("包名", "隔离组", "合同摘要")],
            [q[k] for k in ("package", "group", "contract")],
        )
        eq(q["peers"], sorted(v["a_id"] for v in items.values() if v["group"] == q["group"]))
        demand(q["method_result"] is None, "混入模型成绩")
    for label, stage, k in [
        ("runtime", "P5.88/suite.json", "runtime"),
        ("compile", "P5.87/compile.json", "compile"),
    ]:
        location = BASE / (label + ".json")
        if not location.exists():
            location = BASE.parent / stage
        data = parse(location.read_bytes())
        tasks = keyed(data["tasks"])
        eq(sorted(tasks), sorted(i for i, q in items.items() if q["track"] == k))
        eq(data["suite"], meta[k]["suite"])
        eq(pin(sorted(t["id"] for t in tasks.values())), data["suite"])
        for i, t in tasks.items():
            eq(t["id"], pin({key: value for key, value in t.items() if key != "id"}))
            eq(t["id"], items[i]["contract"])
            eq(t["group"], items[i]["group"])
            eq(len(t["requirements"]), sum(items[i][f] for f in ("checks", "heldout", "legal")))
    for r in meta["releases"]:
        part = [q for q in items.values() if r["version"] in q["versions"]]
        eq(
            [r["tasks"], r["groups"], r["goals"], r["checks"], r["suite"]],
            [
                len(part),
                len({q["group"] for q in part}),
                sum(q["goals"] for q in part),
                sum(q["checks"] for q in part),
                pin(sorted(q["contract"] for q in part)),
            ],
        )
    return meta, items


def counts(index, credits):
    n = len(index)
    unresolved = sorted(i for i in index if credits.get(i) is None)
    fixed = sum(credits.get(i) is True for i in index)
    failed = sum(credits.get(i) is False for i in index)
    groups = defaultdict(list)
    for i, q in index.items():
        groups[q["group"]].append(credits.get(i))
    report = []
    for g, values in sorted(groups.items()):
        sums = values.count(True)
        report.append(
            dict(
                group=g,
                count=len(values),
                fixed=sums,
                rate=None if None in values else sums / len(values),
            )
        )
    return dict(
        suite=pin(sorted(q["contract"] for q in index.values())),
        denominator=n,
        fixed=fixed,
        failed=failed,
        unresolved=unresolved,
        rate=None if unresolved else fixed / n,
        group_count=len(groups),
        group_macro_rate=None if unresolved else math.fsum(q["rate"] for q in report) / len(groups),
        groups=report,
    )


def recount(data):
    meta, items = verify()
    runtime = {r["suite"]: r["version"] for r in meta["releases"]}
    if data["suite"] == meta["compile"]["suite"]:
        eq(data["schema"], "miragent-compile-v1")
        eq(data["runtime_FR_credit"], 0)
        version = "compile"
        index = {i: q for i, q in items.items() if q["track"] == "compile"}
    else:
        demand(data["suite"] in runtime, "未知分母")
        eq(data["schema"], "miragent-fr-v1")
        version = runtime[data["suite"]]
        index = {i: q for i, q in items.items() if version in q["versions"]}
    demand(bool(re.fullmatch("[a-f0-9]{64}", data["run"])), "不完整的运行标识")
    records = keyed(data["results"])
    demand(records.keys() <= index.keys(), "越界编号")
    votes = {}
    for i, r in records.items():
        points = r["credit"]
        demand(points is None or type(points) is bool, "分数格式错误")
        required = index[i]["heldout"] + index[i]["legal"] + index[i]["checks"]
        if version == "compile":
            s = r["state"]
            checks = r["checks"]
            if s == "delivered":
                eq(len(checks), required)
                pending = any(q in ("missing", "inconclusive") for q in checks.values())
                eq(points, None if pending else all(v == "pass" for v in checks.values()))
            else:
                demand(
                    s in ("missing", "no_patch", "method_timeout", "invalid_edit", "unchanged")
                    and not checks,
                    "意外编译提交",
                )
                eq(points, None if s == "missing" else False)
        else:
            eq(r["role"], "method")
            eq(r["required"], required)
            demand(
                r["outcome"]
                in (
                    "pass",
                    "failed_target",
                    "failed_semantic",
                    "failed_target_and_semantic",
                    "no_patch",
                    "method_timeout",
                    "invalid_edit",
                    "unchanged",
                    "unresolved",
                ),
                "意外运行结论",
            )
            eq(points, None if r["outcome"] == "unresolved" else r["outcome"] == "pass")
            if points is True:
                demand(
                    r["received"] == required and not r["missing"] and not r["unresolved"],
                    "不完整的成功记录",
                )
        votes[i] = points
    result = counts(index, votes)
    if version == "compile":
        eq(sorted(index), sorted(records))
        eq(data["compile_rate"], result["rate"])
        for k in ("suite", "denominator", "fixed", "failed", "unresolved"):
            eq(data[k], result[k])
        return {
            **{
                k: data[k]
                for k in ("suite", "denominator", "fixed", "failed", "unresolved", "compile_rate")
            },
            "version": version,
        }
    eq(data["missing"], sorted(set(index) - set(records)))
    eq(data["outcomes"], dict(Counter(q["outcome"] for q in records.values())))
    for k, v in result.items():
        eq(data[k], v)
    if version in ("fr-5", "fr-6"):
        levels = {q["evidence"] for q in index.values()}
        eq(sorted(data["by_calibration"]), sorted(levels))
        parts = {}
        for kind in levels:
            part = counts({i: q for i, q in index.items() if q["evidence"] == kind}, votes)
            part.pop("groups")
            eq(data["by_calibration"][kind], part)
            parts[kind] = part
        result["by_calibration"] = parts
    result.pop("groups")
    result["version"] = version
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=["verify", "case", "recount"])
    p.add_argument("item", nargs="?")
    p.add_argument("--pin")
    args = p.parse_args()
    if args.command == "recount":
        demand(args.pin and args.item, "缺评分报告及可信摘要")
        file = Path(args.item)
        demand(file.stat().st_size < 32 * 1024**2, "请提供汇总报告")
        b = file.read_bytes()
        eq(digest(b), args.pin)
        result = recount(parse(b))
    else:
        meta, data = verify()
        if args.command == "verify":
            result = dict(
                valid=True,
                total=len(data),
                tiers=meta["levels"],
                tasks=meta["runtime"]["tasks"],
                groups=meta["runtime"]["groups"],
                compile_separate=meta["compile"]["compile_cases"],
                method_trials=0,
            )
        else:
            demand(args.item in data, "请给出完整的原编号")
            result = data[args.item]
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
