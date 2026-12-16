"""Read the frozen ledgers and derive the 120-row evaluation scope without running any target."""

from collections import Counter
from pathlib import Path
import csv, hashlib, io, json, sys

HERE = Path(__file__).resolve().parent
FROZEN = {
    "eval": (
        "repair/P5.89/cases.jsonl",
        "795764e97d6e17afd2ca5258faca69a67bbcc8d9973394cb320200810b4a6d71",
    ),
    "pairs": (
        "feasibility/P5.95/cases.jsonl",
        "cd46881249dc97e42d555dd61e408ce680562c1559e022ae11d446a616475c6b",
    ),
    "fixes": (
        "reference_fixes/P5.101/checks.jsonl",
        "c6de6f64f5508c048a45098f7f6eefd21d9d789f7f17111d5121f3389ffe77f5",
    ),
}
LABEL = {
    "paired": "运行期 · 有成功对照",
    "original_only": "运行期 · 缺成功对照",
    "archived_summary": "运行期 · 仅汇总",
    "compile": "编译差分 · 单独计分",
    "missing": "缺原始入口",
}
ORIGIN = {"backport": "局部回移植", "authored": "自行实现", "adapted": "适配旧版"}
REASON = {
    "ok": "原版 UB 与同目标参考通过均有记录",
    "build": "相同输入编译拒绝",
    "mixed": "编译拒绝及其他缺口",
    "abort": "原始目标中止",
    "client": "成功记录的输入不同",
    "diagnostic": "另有诊断",
    "weaker": "改变检查条件后通过",
    "summary": "缺两端逐次结果",
    "compile": "按指定编译差分条件考核",
    "missing": "缺原始测试入口",
}
EXTRA = {
    "matched": "原生与 Miri 匹配",
    "matched_linux": "原生与 Linux 目标 Miri 匹配",
    "none": "未追加该项",
    "diagnostic_hold": "原生匹配，Miri 需复核",
}
HOLD = {"A-022", "A-050", "A-063", "A-083", "A-104", "A-108"}
COMPILE = {"A-075", "A-078", "A-082", "A-119"}
MISSING = {"A-002", "A-004", "A-028", "A-039", "A-040", "A-041"}
SUMMARY = {"A-008", "A-016", "A-046"}


def demand(cond, msg):
    if not cond:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def packed(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def source(key):
    path, pin = FROZEN[key]
    p = (HERE / "inputs" / (key + ".jsonl")) if (HERE / "inputs").is_dir() else HERE.parent / path
    raw = p.read_bytes()
    demand(p.resolve() == p and digest(raw) == pin, "source integrity " + key)
    rows = [json.loads(l) for l in raw.splitlines()]
    ix = {v["a_id"]: v for v in rows}
    demand(len(rows) == len(ix), "duplicate " + key)
    return ix


def merge(base, ref, fixes):
    demand(set(base) == {f"A-{k:03}" for k in range(1, 121)}, "120 unique IDs")
    demand(set(ref) == set(base) - COMPILE - MISSING, "runtime IDs")
    demand(set(fixes) == {i for i, r in ref.items() if r["recommended"] is False}, "candidate scope")
    out = []
    for i, a in sorted(base.items()):
        v = ref.get(i)
        m = fixes.get(i)
        kind = a["evidence"]
        rt = v is not None
        paired = kind == "paired"
        usable = rt and i not in SUMMARY
        demand(
            a["a_id"] == i
            and a["method_result"] is None
            and a["track"] == ("runtime" if rt else "compile" if i in COMPILE else "missing"),
            "tracks",
        )
        demand(
            (i in COMPILE) == (kind == "compile")
            and (i in MISSING) == (kind == "missing")
            and (i in SUMMARY) == (kind == "archived_summary"),
            "partition",
        )
        memberships = {k: k in a["versions"] for k in ("fr-4", "fr-5", "fr-6")}
        demand(list(memberships.values()) == [paired, usable, rt], "version membership")
        if v:
            demand(
                (
                    v["a_id"],
                    v["package"],
                    v["group"],
                    v["contract"],
                    v["target_count"],
                    v["configuration_count"],
                    v["level"],
                )
                == (i, a["package"], a["group"], a["contract"], a["goals"], a["checks"], kind),
                "same contract " + i,
            )
            demand(
                a["heldout"] == 1
                and v["admitted_historical"] is paired
                and v["paired_reference_pass"] is paired
                and v["original_ub_supported"] is usable
                and v["recommended"] is (paired and i not in HOLD),
                "historical proof",
            )
            demand(
                (v["reference_ordinary"] == "diagnostic_hold") == (i in HOLD)
                and v["new_target_runs"] == 0
                and (v["reason"] == "ok") == paired,
                "prior status",
            )
        if m:
            demand(
                m["a_id"] == i
                and m["archive"] == v["original_archive"]
                and m["ordinary"] == ("independent" if i in HOLD else "frozen")
                and m["native_profiles"] == m["miri_profiles"] == 2
                and m["old_target_runs"] == m["repair_target_runs"] == 0,
                "maintenance only",
            )
            demand(
                m["extra"] in EXTRA and (m["extra"] == "diagnostic_hold") == (i in {"A-022", "A-093"}),
                "additional tests",
            )
        out.append(
            dict(
                a_id=i,
                package=a["package"],
                group=a["group"],
                tier=kind,
                track=a["track"],
                versions=memberships,
                formal_runtime=paired,
                extended_runtime=rt,
                compile_separate=i in COMPILE,
                excluded=i in MISSING,
                preferred=bool(v and v["recommended"]),
                original_ub_supported=usable if rt else None,
                same_target_reference=paired if rt else None,
                prior_review=i in HOLD,
                reason=v["reason"] if v else kind,
                note=v["action"] if v else a["note"],
                detail=v["note"] if v else a["summary"],
                original=v["original_version"] if v else None,
                reference=v["reference_version"] if v else None,
                ordinary_reference=v["reference_ordinary"] if v else None,
                contract=a["contract"],
                goals=a["goals"],
                configurations=a["checks"],
                heldout=a["heldout"],
                patch=m["patch"] if m else None,
                origin=m["origin"] if m else None,
                extra=m["extra"] if m else None,
                maintenance_ordinary="matched" if m else None,
                maintenance_target="unverified" if m else None,
                method_result=None,
            )
        )
    return out


def summarize(rows):
    parts = {k: sum(1 for t in rows if t["tier"] == k) for k in LABEL}
    demand(parts == dict(paired=76, original_only=31, archived_summary=3, compile=4, missing=6), "tiers")
    sizes = {}
    for k in ("fr-4", "fr-5", "fr-6"):
        group = [t for t in rows if t["versions"][k]]
        sizes[k] = dict(
            tasks=len(group),
            groups=len({t["group"] for t in group}),
            goals=sum(t["goals"] for t in group),
            required=sum(t["configurations"] for t in group),
            heldout=sum(t["heldout"] for t in group),
        )
    demand(
        [(v["tasks"], v["groups"], v["required"], v["heldout"]) for v in sizes.values()]
        == [(76, 71, 223, 76), (107, 99, 305, 107), (110, 102, 315, 110)],
        "calibration",
    )
    counts = Counter(t["reason"] for t in rows if t["extended_runtime"] and not t["formal_runtime"])
    demand(
        dict(counts) == dict(build=19, mixed=2, abort=5, client=3, diagnostic=1, weaker=1, summary=3),
        "pending reasons",
    )
    return dict(
        total=len(rows),
        tiers=parts,
        preferred=sum(t["preferred"] for t in rows),
        pending=sum(counts.values()),
        reasons=dict(counts),
        runtime=sizes,
        compile_separate=sorted(COMPILE),
        missing=sorted(MISSING),
        summary_only=sorted(SUMMARY),
        prior_review=sorted(HOLD),
        maintenance=sum(bool(t["patch"]) for t in rows),
        extra_review=[t["a_id"] for t in rows if t["extra"] == "diagnostic_hold"],
        method_runs=0,
        new_target_runs=0,
    )


def csv_data(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(
        [
            "编号",
            "软件包",
            "证据组",
            "使用建议",
            "正式运行期 fr-4",
            "原版有逐次证据 fr-5",
            "扩展运行期 fr-6",
            "独立编译差分",
            "缺入口",
            "建议优先",
            "原版",
            "旧参考版",
            "对照情况",
            "旧参考普通检查待复核",
            "本轮补丁来源",
            "补丁普通检查",
            "补丁追加接口检查",
            "补丁原目标",
            "隔离组",
            "目标数",
            "配置数",
            "说明",
            "补丁 SHA-256",
        ]
    )

    def mark(v):
        return "是" if v else "否"

    for t in rows:
        rt = t["extended_runtime"]
        m = bool(t["patch"])
        use = (
            "优先使用"
            if t["preferred"]
            else (
                "有原目标对照，额外检查待复核"
                if t["formal_runtime"]
                else (
                    "扩展评测，单列缺口"
                    if t["tier"] == "original_only"
                    else (
                        "仅扩展评测，单列汇总依据"
                        if rt
                        else "编译差分单独报告" if t["compile_separate"] else "暂不评测"
                    )
                )
            )
        )
        w.writerow(
            [
                t["a_id"],
                t["package"],
                LABEL[t["tier"]],
                use,
                *[mark(t["versions"][k]) for k in ("fr-4", "fr-5", "fr-6")],
                mark(t["compile_separate"]),
                mark(t["excluded"]),
                mark(t["preferred"]) if rt else "",
                t["original"],
                t["reference"],
                REASON[t["reason"]],
                mark(t["prior_review"]) if rt else "",
                ORIGIN.get(t["origin"], ""),
                "开发、发布配置均匹配" if m else "",
                EXTRA.get(t["extra"], ""),
                "未验证" if m else "",
                t["group"],
                t["goals"],
                t["configurations"],
                t["detail"],
                t["patch"],
            ]
        )
    return buf.getvalue().encode("utf-8-sig")


def products():
    rows = merge(*[source(k) for k in FROZEN])
    summary = summarize(rows)
    return {
        "scope.jsonl": ("".join(packed(t) + "\n" for t in rows)).encode(),
        "summary.json": (json.dumps(summary, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode(),
        "scope.zh.csv": csv_data(rows),
    }


def check(folder):
    for n, raw in products().items():
        p = folder / n
        demand(p.resolve() == p and p.read_bytes() == raw, "changed " + n)
    return json.loads((folder / "summary.json").read_bytes())


if __name__ == "__main__":
    x = check(HERE / "P5.102" if (HERE / "P5.102").is_dir() else HERE)
    print(
        json.dumps(
            dict(
                valid=True,
                total=x["total"],
                tiers=x["tiers"],
                preferred=x["preferred"],
                maintenance=x["maintenance"],
            )
        )
    )
