"""Build the 110-task metadata release. No programs, raw diagnostics or execution commands are included."""

from baseline import *
from collections import Counter, defaultdict

OUT = HERE / "P5.95"
LEVEL = {"paired": "同题双端", "original_only": "缺成功参考", "archived_summary": "缺逐次记录"}
NORMAL = {"diagnostic_hold": "需复核", "matched": "输出一致", "profile_flag": "仅调试标志不同"}
CAUSE = {
    "ok": "原目标通过",
    "build": "参考端编译拒绝",
    "mixed": "编译及其他缺口",
    "abort": "参考端中止",
    "client": "输入不匹配",
    "diagnostic": "另有诊断",
    "weaker": "仅放宽检查通过",
    "summary": "缺逐次记录",
}
EXTRA = {
    "A-001": "参考端另有 6 条正常记录，所用输入与两个原目标都不同。",
    "A-008": "原版有诊断摘录，参考汇总 2/2 通过。缺双端逐次结果。",
    "A-016": "两段诊断摘录与旧版源码位置相符，参考汇总 4/4 通过。缺双端逐次结果。",
    "A-022": "两个迁移版测试各通过 3 次。两处构造语法均变化，不能按相同输入计入。",
    "A-046": "参考汇总 2/4 通过，有一个目标中止，另缺双端逐次结果。",
    "A-061": "原输入对应 6 条编译失败记录。其他输入的 3 条正常记录不计。",
    "A-063": "参考项目的成功输入与原目标不同，另有参考端诊断。",
    "A-068": "除类型不匹配外，另一原始目标有未决诊断。",
    "A-070": "相同输入的 3 次记录均止于编译，涉及借用期约束。6 条正常记录对应其他输入。",
    "A-072": "相同输入的 3 次记录均止于编译。其他输入的 3 条正常记录不计。",
    "A-076": "参考端拒绝编译，旧端另缺一项历史进程状态。保留原诊断记录。",
    "A-083": "留存材料同时存在编译拒绝和其他诊断，未证实所有原目标通过。",
    "A-102": "保持原检查的 4 条记录全部失败。另 12 条通过记录改变了检查要求。",
}
NEXT = {
    "ok": "保留原目标对照。",
    "build": "缺保持原输入可编译且运行通过的参考修复。另存静态拒绝证据。",
    "mixed": "缺完整原始记录及同条件通过的修复证明。",
    "abort": "缺所有原始目标正常完成并满足断言的参考结果。",
    "client": "缺固定原输入下的成功参考记录。迁移版单列。",
    "diagnostic": "缺所有原目标同时通过的参考记录。",
    "weaker": "缺保持原检查要求的参考成功记录。",
    "summary": "缺匹配原工程与两端版本的逐次运行记录。",
}
SEPARATE = {2, 4, 28, 39, 40, 41, 75, 78, 82, 119}
EXPECTED = {"A-%03d" % n for n in range(1, 121) if n not in SEPARATE}


def js_lines(rows):
    return b"".join(
        json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        + b"\n"
        for r in rows
    )


def facts():
    base, stats = baseline()
    base = indexed(base)
    check(set(base) == EXPECTED, "original list drift")
    full = frozen(88)
    paired = frozen(83)
    rd = lambda name: indexed(read_csv(HERE / name))
    sources = rd("P5.94/pairs.csv")
    profiles = rd("P5.94/ordinary.csv")
    coverage = rd("P5.95/coverage.csv")
    original = data(88, "checked.csv")
    controls = indexed(original)
    extra = rd("P5.91/excerpts.csv")
    compiler = rd("P5.92/rejections.csv")
    rest = rd("P5.93/findings.csv")
    changes = indexed(data(86, "controls.csv"))
    check(
        all(set(t) == EXPECTED for t in (sources, coverage, controls, profiles))
        and set(extra) | set(compiler) | set(rest) == EXPECTED - set(paired)
        and len(extra) + len(compiler) + len(rest) == len(EXPECTED) - len(paired),
        "disjoint pending subsets",
    )
    check(set(changes) <= set(paired), "unproven maintenance")
    groups = defaultdict(list)
    for i, t in sorted(full.items()):
        groups[t["group"]].append(i)
    rows = []
    for i, d in base.items():
        v, t, a, o, g = sources[i], full[i], controls[i], profiles[i], coverage[i]
        good = i in paired
        check(
            d["contract"] == t["id"] == v["contract"] == a["contract"]
            and v["old_tree"] == t["old"]
            and v["reference_tree"] == t["reference"]
            and mark([v["old_tree"], v["reference_tree"]]) == d["source_pair"]
            and d["group"] == t["group"] == v["group"]
            and good == (a["calibration"] == "paired") == (o["paired"] == "True")
            and int(g["goals"]) == int(g["exact_source_found"]) == d["goals"],
            "stale task join",
        )
        outcome = o["result"]
        if good:
            check(
                d["reference_passing_observations"] > 0
                and a["reference"] == "pass"
                and a["original"] == "failed_target"
                and d["level"] == "paired",
                "missing pair",
            )
            key, detail, proof = "ok", "历史记录显示原版触发 UB，参考版通过原目标。", d["evidence"]
        elif i in extra:
            key, detail, proof = "summary", EXTRA[i], extra[i]["identity"]
            check(extra[i]["admitted"] == "False", "summary cannot promote")
        elif i in compiler:
            c = compiler[i]
            check(
                c["prior_contract"] == t["id"] and c["reference_pass"] == "False",
                "unmatched compiler evidence",
            )
            key = "mixed" if c["category"] in ("mixed_diagnostic", "missing_process") else "build"
            detail = EXTRA.get(i, c["reason"] + "。")
            if c["archive_check"] == "both_rejected":
                detail += " 已有维护改动也拒绝编译。"
            proof = c["evidence"]
        else:
            r = rest[i]
            check(r["prior_contract"] == t["id"], "secondary evidence identity")
            key = {
                "reference_abort": "abort",
                "same_input_compile_rejection": "build",
                "unchanged_checks_fail": "weaker",
                "different_input": "client",
                "reference_build_and_diagnostics": "diagnostic",
            }[r["conclusion"]]
            detail = EXTRA.get(i, "参考端在原测试上中止，未达到正常通过条件。")
            proof = r["support"]
        advice = NEXT[key]
        if i == "A-046":
            advice += " 还缺中止目标的成功修复。"
        if i == "A-068":
            advice = "缺两个目标都通过的同一版本参考修复。"
        if outcome == "diagnostic_hold":
            advice += " 本轮独立普通功能检查出现诊断，建议暂缓。"
        if outcome == "profile_flag":
            advice += " 调试开关按配置分列。"
        check(valid(proof) and valid(o["evidence"]) and valid(g["investigation_digest"]), "evidence ID")
        rows.append(
            dict(
                a_id=i,
                group=t["group"],
                peers=groups[t["group"]],
                package=v["package"],
                original_version=v["original_version"],
                reference_version=v["reference_version"],
                original_archive=v["old_archive"],
                reference_archive=v["reference_archive"],
                original_tree=t["old"],
                reference_tree=t["reference"],
                contract=t["id"],
                level=d["level"],
                target_count=d["goals"],
                configuration_count=d["profiles"],
                source_phase=d["source"],
                original_ub_supported=d["level"] != "archived_summary",
                paired_reference_pass=good,
                admitted_historical=good,
                reason=key,
                reference_ordinary=outcome,
                reference_ordinary_checks=int(o["observations"]),
                recommended=good and outcome in ("matched", "profile_flag"),
                prior_variance=a["previous_behavior_difference"] == "True",
                limited=a["private_test"] == "heldout_limited",
                has_separate_maintenance=i in changes,
                new_target_runs=0,
                evidence=mark([d["evidence"], g["investigation_digest"], proof, o["evidence"]]),
                note=detail,
                action=advice,
            )
        )
    return rows


def as_zh(r):
    yn = lambda b: "是" if b else "否"
    return {
        "原编号": r["a_id"],
        "包名": r["package"],
        "历史双端准入": yn(r["admitted_historical"]),
        "建议使用": yn(r["recommended"]),
        "证据": LEVEL[r["level"]],
        "主因": CAUSE[r["reason"]],
        "原版": r["original_version"],
        "参考版": r["reference_version"],
        "隔离组": r["group"],
        "组内原题": " ".join(r["peers"]),
        "原目标数": r["target_count"],
        "原配置数": r["configuration_count"],
        "本轮参考端普通检查": NORMAL[r["reference_ordinary"]],
        "有其他历史行为差异": yn(r["prior_variance"]),
        "留出覆盖有限": yn(r["limited"]),
        "另有维护改动对照": yn(r["has_separate_maintenance"]),
        "来源": r["source_phase"],
        "逐题依据": r["note"],
        "处置": r["action"],
        "证据摘要": r["evidence"],
    }


def describe(rows):
    return dict(
        cases=len(rows),
        groups=len({r["group"] for r in rows}),
        packages=len({r["package"] for r in rows}),
        goals=sum(r["target_count"] for r in rows),
        configurations=sum(r["configuration_count"] for r in rows),
        conclusion=dict(Counter(r["reason"] for r in rows)),
        normal=dict(Counter(r["reference_ordinary"] for r in rows)),
        selection=mark([r["a_id"] for r in rows]),
        contents=mark(rows),
    )


def exports():
    rows = facts()
    subsets = dict(
        all=rows,
        admitted=[r for r in rows if r["admitted_historical"]],
        recommended=[r for r in rows if r["recommended"]],
        pending=[r for r in rows if not r["admitted_historical"]],
        review=[r for r in rows if r["reference_ordinary"] == "diagnostic_hold"],
    )
    catalog = dict(
        schema="miragent-a110-reference-v1",
        base="05c18bc",
        date="2026-12-16",
        historical_original_supported=sum(r["original_ub_supported"] for r in rows),
        method_runs=0,
        new_original_target_runs=0,
        new_reference_target_runs=0,
        subsets={name: describe(items) for name, items in subsets.items()},
    )
    files = {"catalog.json": catalog, "cases.jsonl": js_lines(rows)}
    for name in ["admitted", "recommended", "pending"]:
        files[name + ".jsonl"] = js_lines(subsets[name])
    for name in ["all", "admitted", "pending", "review", "recommended"]:
        files[name + ".zh.csv"] = [as_zh(r) for r in subsets[name]]
    return files


if __name__ == "__main__":
    a = settings()
    files = exports()
    publish(files, a.create, OUT)
    print({k: q["cases"] for k, q in files["catalog.json"]["subsets"].items()})
