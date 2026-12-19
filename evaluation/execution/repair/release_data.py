"""Build non-sensitive per-case records and a portable accounting view for the original 120 IDs."""

from population import *
from source_records import PINS
import score as sc
import compile_score as cs
import fr_core as fr

TITLE = {
    "paired": "双端校准",
    "original_only": "缺成功对照",
    "archived_summary": "历史汇总",
    "compile": "编译差分",
    "missing": "缺原入口",
}
TRACK = {"runtime": "运行期", "compile": "编译差分", "missing": "缺件"}
WHY = {
    "different_inputs": "参考版更换了测试文件，按原版入口考核候选。",
    "compile_rejection": "参考版拒绝编译原测试，未验证存在同时满足两项要求的修复。",
    "reference_build_rejection": "原测试在参考版无法编译。候选仍须通过原测试和留出。",
    "defined_abort": "参考版仍会中止，不能据此判定候选已修复。",
    "no_equivalent_runtime_pair": "保留原始失败。没有同条件的成功样本。",
    "mixed_diagnostic": "参考版既有编译拒绝，也出现了其他诊断。",
    "missing_process": "一个历史退出码缺失。同入口有另一配置的完整失败记录。",
    "reference_diagnostic": "参考版另有诊断，未将该版本作为成功答案。",
    "weakened_checks_only": "参考版仅在忽略泄漏时通过。评分保留泄漏检查。",
    "summary_without_process_logs": "历史汇总列出测试及各配置退出状态，逐次原始日志缺失。",
    "": "原版在原目标上失败，参考版通过。两端均通过独立留出。",
}
NOTES = {
    "original_negative_entries_only": "只保留原始测试入口。",
    "additional_archived_project": "核对了原档的额外项目和三次运行记录。",
    "also_requires_debug_after_old_abort": "调试与发布配置都要通过。",
    "only_unweakened_default_profile": "只采用未弱化检查的默认配置。",
    "historical_project_without_lock": "早期项目未附依赖锁。",
    "one_missing_historical_exit": "新提交需要交齐所有配置的进程状态。",
    "earlier_configuration_from_wrapper_audit": "早批配置依据归档包装程序的核验记录。",
    "use_final_repeated_matrix": "按最终矩阵及重复测量确定目标。",
    "all_leak_checks_retained": "原始四种配置均保留。",
    "two_profiles_by_name": "测试名、两个项目和依赖锁均已对齐。",
    "": "",
}
LEVELS = {
    "heldout_limited": "留出覆盖有限",
    "heldout_standard": "本轮新增留出",
    "previous_private": "已有私有留出",
}


def ledger():
    tasks = keyed(get(88, "checked.csv"), ids=RUNTIME)
    compiled = keyed(get(87, "compiled.csv"), ids=SCORES)
    checked = keyed(get(86, "controls.csv"))
    versions = {label: keyed(sc.suite(label)) for label in sc.LEGACY_RELEASES}
    runtime = versions["fr-6"]
    static = keyed(cs.suite()["tasks"])
    siblings = defaultdict(list)
    for i in sorted(IDS):
        siblings[TASKS[i]["isolation_group"]].append(i)
    out = []
    for i in sorted(IDS):
        task = TASKS[i]
        group = task["isolation_group"]
        track = "runtime" if i in tasks else "compile" if i in compiled else "missing"
        data = tasks.get(i, {})
        category = data.get("calibration", track)
        maintenance = i in checked or i in compiled
        releases = [label for label, items in versions.items() if i in items]
        if i in tasks:
            target = runtime[i]
            goals, checks = int(data["goals"]), int(data["target_checks"])
            legal = 0
            heldout = 1
            limited = data["private_test"] == "heldout_limited"
            variance = flag(data["previous_behavior_difference"])
            reason = WHY[data["caveat"]]
            note = NOTES[data["note"]]
            if i == "A-046":
                note += "参考版有两项配置中止。"
            if i == "A-053":
                note += "采用原先指定的单一模型范围。"
            if i == "A-116":
                note += "原目标对接口契约敏感。"
            if i in checked:
                note += "单文件维护改动通过两项原始配置和独立留出。"
            if limited:
                note += "留出检查覆盖面较窄。"
            if variance:
                note += "曾观察到其他正常行为差异。"
            view = LEVELS[data["private_test"]]
            require(
                target["id"] == data["contract"] and len(target["requirements"]) == checks + heldout,
                "missing check",
            )
        elif i in compiled:
            target = static[i]
            goals = checks = int(compiled[i]["targets"])
            legal = heldout = 1
            limited = variance = False
            reason = "按预期原因拒绝编译，正常功能和私有回归均需通过。"
            note = "使用独立编译修复率，排除在运行期 FR 之外。"
            view = "私有回归"
            require(
                target["id"] == compiled[i]["task"]
                and len(target["requirements"]) == checks + heldout + legal,
                "missing compile check",
            )
        else:
            target = {}
            goals = checks = heldout = legal = 0
            limited = variance = False
            reason = "原始交付中尚未核到该编号的有效测试入口。"
            note = "需要对应原版入口和可核对的执行记录。"
            view = "未接入"
        require(
            re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,74}", task["crate"]), "unexpected display name"
        )
        out.append(
            dict(
                a_id=i,
                package=task["crate"],
                group=group,
                peers=siblings[group],
                track=track,
                evidence=category,
                tier=TITLE[category],
                versions=releases,
                goals=goals,
                checks=checks,
                legal=legal,
                heldout=heldout,
                control=view,
                limited=limited,
                prior_variance=variance,
                maintenance=maintenance,
                summary=reason,
                note=note,
                contract=target.get("id", ""),
                method_result=None,
            )
        )
    return out


def table_view(items):
    def answer(v):
        return "是" if v else "否"

    return table(
        [
            {
                "原编号": r["a_id"],
                "包名": r["package"],
                "隔离组": r["group"],
                "同组编号": " ".join(r["peers"]),
                "计分轨道": TRACK[r["track"]],
                "证据层": r["tier"],
                "运行期清单": " ".join(r["versions"]),
                "目标数": r["goals"],
                "必过配置": r["checks"],
                "正常对照": r["legal"],
                "独立留出": r["heldout"],
                "留出说明": r["control"],
                "其他历史行为差异": answer(r["prior_variance"]) if r["track"] == "runtime" else "不适用",
                "核对维护改动": answer(r["maintenance"]),
                "判据或缺口": r["summary"],
                "附注": r["note"],
                "方法结果": "未测量" if r["contract"] else "不适用",
                "合同摘要": r["contract"],
            }
            for r in items
        ]
    )


def build(create=False):
    cases = ledger()
    data = serialize(cases)
    versions = []
    for name, (stage, pin) in sc.LEGACY_RELEASES.items():
        ts = sc.suite(name)
        include = [r for r in cases if name in r["versions"]]
        require(sorted(keyed(ts)) == sorted(keyed(include)), "wrong denominator")
        versions.append(
            dict(
                version=name,
                tasks=len(ts),
                groups=len({t["group"] for t in ts}),
                goals=sum(r["goals"] for r in include),
                checks=sum(r["checks"] for r in include),
                suite=pin,
            )
        )
    index = dict(
        version="fr-6",
        total=len(cases),
        levels=dict(Counter(r["evidence"] for r in cases)),
        runtime=get(88, "summary.json"),
        compile=get(87, "compile-summary.json"),
        maintenance=get(86, "summary.json"),
        method_results=0,
        runtime_rate=None,
        compile_rate=None,
        register=sha(data),
        releases=versions,
    )
    publish(
        89,
        {
            "catalog.json": encoded(index),
            "cases.jsonl": data,
            "status.zh.csv": table_view(cases),
            "releases.csv": table(versions),
        },
        create,
    )
    return index


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--create", action="store_true")
    print(build(p.parse_args().create)["levels"])
