"""Read-only checks for the P5.120 summary delivery of the 110 runtime questions.

The stage changes nothing about a question: the formal, pending, candidate, link, control,
requirement, conflict, ledger and receipt-index tables equal their P5.119 predecessors byte for
byte. What it adds is the consolidated delivery. Every table is derived from frozen public inputs
and tied to the others by the original number and the task digest:

  overview.jsonl/.csv      all 110 original questions: runtime status, freeze and the separate
                           compile-differential or special conclusion side by side, never added;
  admitted.jsonl/.csv      the 90 runtime-admitted questions in one shape (baseline and maintainer);
  backlog.jsonl/.csv       the 20 pending questions: evidence, what was tried, what is missing;
  freeze.jsonl/.csv        the 90 recommended for freezing with every review flag, and the 20 left out;
  calibration.jsonl/.csv   the 17 compile-differential candidates calibrated in P5.117 and P5.118;
  variants.jsonl/.csv      the independent maintenance version and the two variants of P5.119;
  revisions.jsonl/.csv     every published maintainer revision and every comparison arm;
  receipts.jsonl           the receipt index (472), unchanged; receipts.zh.csv counts it per question;
  batches.jsonl/.csv       per stage: newly admitted, restored, deferred, unresolved;
  LIMITS.zh.md             the known limitations; summary.json the recomputed public statistics.

The public part recomputes every table from the frozen inputs and requires it byte for byte. An
admitted count stands on per-binding records: every link passes and names the record it rests on,
so no table row count replaces a run record. --controlled reads all indexed receipts back from the
controlled root and reruns the controlled checks of P5.118 and P5.119; --self-test applies faults to
an isolated copy and each must be rejected. No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.120/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.120/verify.py --stats
    python3 -I -B evaluation/execution/regression_review/P5.120/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.120/verify.py --self-test
"""
import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.name
DIGEST = re.compile(r"[a-f0-9]{64}")
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
DATE = "2026-12-17"
PREV = "P5.119"
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv", "receipts.jsonl")
PAIRS = ("overview", "admitted", "backlog", "freeze", "calibration", "variants", "revisions", "batches")
OWN = ("README.md", "LIMITS.zh.md", "receipts.zh.csv", "summary.json", "verify.py") + IDENTICAL + tuple(p + e for p in PAIRS for e in (".jsonl", ".zh.csv"))
LABEL = {"overview": "总表", "admitted": "已准入表", "backlog": "待办表", "freeze": "冻结集", "calibration": "编译差分校准表", "variants": "特殊变体表",
         "revisions": "修订索引", "batches": "批次统计", "receipts": "回执汇总"}
# The stage that published the specification and patch of each maintainer revision.
REVISION_FILE = {
    "A-001-r0": "P5.108", "A-008-r0": "P5.108", "A-013-r0": "P5.108", "A-016-r0": "P5.108", "A-019-r0": "P5.108", "A-019-r1": "P5.108", "A-020-r0": "P5.108",
    "A-022-r0": "P5.108", "A-025-r0": "P5.108", "A-029-r0": "P5.108", "A-033-r0": "P5.108", "A-036-r0": "P5.108", "A-046-r0": "P5.108", "A-052-r0": "P5.108",
    "A-057-r0": "P5.108", "A-059-r0": "P5.108", "A-060-r0": "P5.108", "A-061-r0": "P5.108", "A-063-r0": "P5.108", "A-065-r0": "P5.108", "A-065-r1": "P5.108",
    "A-068-r0": "P5.108", "A-070-r0": "P5.108", "A-072-r0": "P5.108", "A-073-r0": "P5.108", "A-074-r0": "P5.108", "A-076-r0": "P5.108", "A-079-r0": "P5.108",
    "A-080-r0": "P5.108", "A-081-r0": "P5.108", "A-083-r0": "P5.108", "A-086-r0": "P5.108", "A-090-r0": "P5.108", "A-090-r1": "P5.108", "A-093-r0": "P5.108",
    "A-093-r1": "P5.108", "A-094-r0": "P5.108", "A-102-r0": "P5.108",
    "A-019-r2": "P5.110", "A-029-r1": "P5.110", "A-033-r2": "P5.110", "A-036-r1": "P5.110", "A-052-r1": "P5.110",
    "A-029-r2": "P5.113", "A-033-r3": "P5.114", "A-036-r2": "P5.115",
}
CALIBRATED_IN = {"A-020": "P5.117", "A-057": "P5.117", "A-059": "P5.117", "A-060": "P5.117", "A-061": "P5.117", "A-063": "P5.117", "A-068": "P5.117",
                 "A-070": "P5.117", "A-072": "P5.117", "A-073": "P5.118", "A-074": "P5.118", "A-076": "P5.118", "A-079": "P5.118", "A-080": "P5.118",
                 "A-081": "P5.118", "A-083": "P5.118", "A-086": "P5.118"}
STAGE_NOTE = {"P5.112": "纠正 7 项跨修订构建引用和 4 项普通回执关联，315 项配置逐绑定可追溯", "P5.113": "A-029 的参考实现改为 r2 并重新受控验证，恢复建议冻结",
              "P5.114": "A-033 的参考实现改为 r3 并重新受控验证，恢复建议冻结", "P5.115": "A-036 的参考实现改为 r2 并重新受控验证，恢复建议冻结，建议冻结 90 题",
              "P5.116": "核对接受项的适用范围，补测 34 项约定缺口检查，数量不变", "P5.117": "9 道编译差分候选校准，5 道入轨", "P5.118": "8 道并发候选校准，5 道入轨",
              "P5.119": "三道特殊题：原判据下都未解决，另立 1 个独立维护版本与 2 个变体"}
# The arms a receipt index entry can name besides a maintainer revision.
ARM_KIND = {"original": "original_release", "reference": "reference_release", "d1": "independent_version", "dep-only": "dependency_only",
            "reference-frozen": "reference_frozen_adapter", "variant-original": "original_variant_adapter", "variant-reference": "reference_variant_adapter",
            "variant-r1": "r1_variant_adapter"}
ARM_TEXT = {"original": "原发行版：原目标的历史运行、配对运行与三端构建", "reference": "上游参考发行版：留出、登记留出、三端构建与特殊题补跑",
            "d1": "独立维护版本 d1：r0 门面加派生依赖修订，不计入运行题", "dep-only": "原门面加派生依赖修订，只用于核对版本归属",
            "reference-frozen": "参考版经原归档适配层", "variant-original": "原版经变体适配层（转发函数加 T: Clone）",
            "variant-reference": "参考版经变体适配层（转发函数加 T: Clone）", "variant-r1": "r1 经变体适配层（转发函数加 T: Clone）"}
ARM_STAGE = {**{k: "P5.119" for k in ("d1", "dep-only", "reference-frozen", "variant-original", "variant-reference", "variant-r1")}, "original": "P5.105", "reference": "P5.106"}
# Why no pending question can be admitted under the original runtime standard.
BLOCKER = {i: "criterion_incompatible" for i in CALIBRATED_IN}
BLOCKER.update({"A-022": "authorization_scope", "A-046": "criterion_incompatible", "A-093": "criterion_incompatible"})
# What each pending question lacks, and whether anything remains that could be done without a new authorization.
MISSING = {
    "A-020": "原判据要求 as_bytes() 对含填充字节的结构体可用且测试正常完成；健全实现只能把字节视图限定为无填充类型。所缺条件：更换原测试，或接受编译期拒绝为修复端判定并另立版本；按编译差分已在 P5.117 入轨。",
    "A-059": "原判据要求 guard.value() 返回的引用在守卫释放后仍可使用；健全实现必须把引用的生命周期绑定到守卫。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.117 入轨。",
    "A-061": "原判据要求借用了局部数据的唤醒句柄能构造 Waker，并在局部变量离开作用域后使用；健全实现要求 W: 'static 或返回守卫。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.117 入轨。",
    "A-068": "into_inner 对持有 None 的句柄取 &u32，健全实现只能返回 Option；covariance 对不变类型收缩生命周期本身就不健全。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.117 入轨。",
    "A-070": "协变断言是对不变类型的错误声明，修正后的断言必然拒绝该程序。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.117 入轨。",
    "A-073": "AtomicBox<Cell<i32>> 跨线程共享必须 T: Send + Sync，原测试共享的是 Cell。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.118 入轨。",
    "A-076": "Rc 的收发端跨线程移动必须 T: Send，共享必须 T: Sync，运行期无法保护。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.118 入轨。",
    "A-079": "HConsed<Rc<u64>> 的句柄跨线程移动与共享必须 T: Send + Sync。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.118 入轨。",
    "A-080": "放入 static 的类型必须 Sync，Deref 产出的引用会被多线程共享，原测试放入的是 Cell。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.118 入轨。",
    "A-081": "assert_send 静态断言本身就是在断言不健全的 Send 实现，健全修复下必然编译失败。所缺条件：更换原测试，或接受编译期拒绝并另立版本；已在 P5.118 入轨。",
    "A-063": "差分一致，但登记的留出在 Miri 下于库内 KeyRef::hash 有 Stacked Borrows 诊断，参考版 0.7.1 与维护修订相同。所缺条件：留出上也健全的参考发行版（新的受控材料），或改变私有回归的协议；原运行判据下同样不可解。",
    "A-074": "维护修订在参考版的位置多一处 E0277（同时约束 Send 与 Sync）；参考版 0.3.6 的 Sync 实现没有约束 T: Sync，自身在 shared_get_alias、get_only 两个工程上仍有 Stacked Borrows 报告。所缺条件：约束同样严格的参考版本；把维护修订放宽到与参考版一致会保留未定义行为，不可取。",
    "A-083": "rc_smuggle 上维护修订多一处 E0277；登记的留出在 Miri 下于库内 rmba.rs:185:38 有悬垂指针诊断，参考版与维护修订相同。所缺条件：修复了留出问题的参考版本；其余同 A-074。",
    "A-060": "参考版 0.8.0 先以 E0061、E0599 因接口变化拒绝，与别名问题无关；维护修订以 E0499 拒绝。所缺条件：参考版在本题上的指定拒绝规则；让维护修订复现接口变化会改变原 API。",
    "A-086": "send_ticket 上参考版以 E0614（write 的返回值改为 Result）拒绝，维护修订以 E0277 拒绝。所缺条件：同 A-060。",
    "A-057": "参考版 0.3.0 删除了该函数；原工程绑定 0.3.0 时，工程自己的库模块先因接口变化编译失败（E0432、E0560），本环境量不到参考版对原目标的诊断。历史记录的 E0599 来自为 0.3.0 另建的适配工程，不是原目标，与维护修订的 E0133 也不同。所缺条件：参考版对原目标的诊断，现有材料里没有，适配工程不能替代。",
    "A-072": "参考版 0.7.31 以 E0080（编译期断言）拒绝，维护修订以 E0599 拒绝，机制不同；zerocopy 0.7.30 与 0.7.31 在本环境的工具链下因 deny 级 lint 无法编译，两个发行版本环境都量不到。所缺条件：能构建两个发行版的适用环境（历史记录是 x86_64 Linux、nightly-2025-08-01）下的受控构建，本机没有该环境。",
    "A-022": "原判据要求两个原目标在 Miri 下正常完成；未定义行为在依赖 crate simd-json-derive-int 0.11.0 的生成代码里，原编辑范围内没有健全修复，参考版 0.12.0 的 Node 接口变了，原输入不能编译。所缺条件：把编辑范围扩大到依赖 crate，或更换依赖锁定；评分接口不接受，属于改变授权范围。独立维护版本 d1 已证明依赖修订可行（原目标、独立普通回归、33 项行为程序都通过），单独记录。",
    "A-046": "oob_index 读只有 1 个元素的 slab[5] 并按值复制，健全实现只能 panic；参考版 0.3.3 与维护修订都是越界检查中止，参考版自己也过不了这一目标，原判据下是 2/4。所缺条件：接受保护性中止为修复端判定（变体 A-046-V1 下参考版与维护修订都是 4/4），或把目标拆开；两者都要另立版本。",
    "A-093": "回调按值拿走旧值，展开时旧值已被释放；原归档适配层不要求 Clone，没有有效值可还。参考版 0.9.11 与维护修订都选择中止，r1 的 Clone 方案被适配层挡住（E0277）。所缺条件：允许适配层加 T: Clone（变体 A-093-V1 下 r1 通过，参考版仍中止），属于修改归档材料。",
}
NEXT = {i: "无：原判据下不可解。编译差分已入轨，按 repair/COMPILE.md 的协议单独使用。" for i in
        ("A-020", "A-059", "A-061", "A-068", "A-070", "A-073", "A-076", "A-079", "A-080", "A-081")}
NEXT.update({
    "A-063": "无：需要上游在留出上也健全的参考版本。",
    "A-074": "无：参考版自身在两个工程上仍有 Stacked Borrows 报告。",
    "A-083": "无：需要上游修复留出问题的参考版本。",
    "A-060": "无：参考版的拒绝来自接口变化，给不出本题的指定拒绝规则。",
    "A-086": "无：参考版的拒绝来自接口变化，给不出本题的指定拒绝规则。",
    "A-057": "无：适配工程不是原目标，重建也量不到参考版对原目标的诊断。",
    "A-072": "需要带历史工具链（nightly-2025-08-01）的环境才能补量原版和参考版；补量后两端拒绝仍不同，不会入轨。",
    "A-022": "如授权把编辑范围扩大到依赖 crate，独立维护版本 d1 可以另立版本入库。",
    "A-046": "如授权改变判据，变体 A-046-V1 可以另立版本入库。",
    "A-093": "如授权修改归档适配层，变体 A-093-V1 可以另立版本入库；参考版仍中止。",
})
FLAG_ZH = {
    "ordinary_review": "独立普通检查出现过诊断，需复核", "profile_flag": "退出成功，调试开关按配置分列", "limited_coverage": "独立普通检查覆盖有限",
    "prior_variance": "有过其他历史行为差异", "separate_maintenance": "单独维护（P5.95 原字段，该表未作解释）", "shared_group": "隔离组内有多道题",
    "restored": "独立复核暂缓后恢复", "reverified": "修订后重新受控验证",
}
FLAG_ORDER = ("restored", "reverified", "ordinary_review", "profile_flag", "limited_coverage", "prior_variance", "separate_maintenance", "shared_group")
TRACK_ZH = {"runtime": "运行题", "compile_differential": "编译差分候选", "special": "特殊题"}
KIND_ZH = {"run": "运行", "build": "构建", "ordinary": "普通回归", "supplementary": "补充程序", "registered": "登记留出", "special_run": "特殊运行",
           "positive": "参考版留出", "original": "原版配对", "holdout": "留出补跑"}
STATUS_ZH = {"selected": "选用（正式集的参考实现）", "pending": "待办题的维护修订", "superseded": "已被后继修订取代", "not_buildable": "原接口下无法构建",
             "comparison_arm": "对照端"}
ORIGIN_ZH = {"authored": "自行编写", "backport": "上游移植", "adapted": "适配", "original_api_review": "保留原接口的复核修订"}
BLOCKER_ZH = {"criterion_incompatible": "不可兼容的原判据", "authorization_scope": "需要改变授权范围"}
AGREEMENT = {"exact": "参考版与维护修订的拒绝代码和位置相同", "same_error_library_line": "同一错误落在库内宏断言处，行号随源码树不同",
             "superset": "同代码同位置，维护修订多一处拒绝", "different": "两端的拒绝不同", "reference_blocked": "参考版在原工程中无法构建，得不到目标本身的诊断",
             "reference_unbuildable": "两个发行版在本环境都无法构建"}
OUTCOME_ZH = {"pass": "通过", "abort": "中止", "panic": "中止", "diagnostic": "未定义行为", "compile_blocked": "编译受阻"}
DETAIL_ZH = {"bounds_check": "越界检查", "bounds_arithmetic": "越界指针运算", "out_of_bounds_access": "越界读取", "abnormal_termination": "异常终止"}
CONCLUSION_ZH = {"calibrated": "校准入轨（编译差分，不计入运行题）", "maintenance_stricter": "维护修订比参考版更严", "holdout_diagnostic": "差分一致但留出有诊断",
                 "differential_mismatch": "两端拒绝不同", "reference_blocked": "参考版受阻", "reference_unbuildable": "参考版无法在本环境构建",
                 "unsolved_dependency_boundary": "未解决：需要改变授权范围", "unsolved_fabrication_required": "未解决：参考版自己也中止", "unsolved_abort_only": "未解决：原边界内只能中止"}
HOLDOUT_SERIES = ("P5_117", "P5_117r", "P5_118", "P5_118r")


def frozen_files(ex):
    names = ["regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + (
        "summary.json", "special.jsonl", "special.zh.csv", "variants.jsonl", "variants.zh.csv", "scope.zh.csv", "a046-targets.zh.csv", "runs.jsonl")]
    names += ["regression_review/%s/%s" % (s, n) for s in ("P5.117", "P5.118") for n in ("calibration.jsonl", "calibration.zh.csv", "runtime-standard.zh.csv")]
    names += ["regression_review/%s/summary.json" % s for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118")]
    names += ["regression_review/%s/verify.py" % s for s in ("P5.118", "P5.119")]
    names += ["regression_review/%s/%s" % (s, n) for s in ("P5.109", "P5.110", "P5.111") for n in ("formal.jsonl", "pending.jsonl", "receipts.jsonl")]
    names += ["regression_review/P5.108/cases.jsonl", "regression_review/P5.110/candidates.jsonl", "regression_review/P5.107/revisions.jsonl",
              "feasibility/P5.95/cases.jsonl", "feasibility/P5.95/pending.jsonl", "feasibility/P5.95/recommended.jsonl"]
    names += ["regression_review/%s/maintainer/%s%s" % (d, n, e) for n, d in sorted(REVISION_FILE.items()) for e in (".json", ".patch")]
    return [ex / n for n in names]


def check(ok, what):
    if not ok:
        raise ValueError(what)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for piece in iter(lambda: f.read(1024 * 1024), b""):
            h.update(piece)
    return h.hexdigest()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(p):
    p = Path(p)
    if p.suffix == ".jsonl":
        return [json.loads(v) for v in p.read_text(encoding="utf-8").splitlines() if v.strip()]
    if p.suffix == ".csv":
        with p.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return json.loads(p.read_text(encoding="utf-8"))


def keyed(items, key="a_id"):
    d = {x[key]: x for x in items}
    check(len(d) == len(items), "重复键 " + key)
    return d


def write_jsonl(p, items):
    p.write_text("".join(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for x in items), encoding="utf-8")


def jsonl_bytes(items):
    return "".join(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for x in items).encode("utf-8")


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "是" if v else "否"
    if isinstance(v, list):
        return "；".join(cell(x) for x in v)
    if isinstance(v, dict):
        return json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return v


def csv_bytes(headers, rows):
    """CSV bytes of a Chinese view; each row is keyed by its header."""
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\n")
    w.writerow(headers)
    for r in rows:
        w.writerow([cell(r[h]) for h in headers])
    return s.getvalue().encode("utf-8")


def check_manifest(stage):
    entries = {}
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        path = (stage / relative).resolve()
        check(relative not in entries and DIGEST.fullmatch(h) and path.is_file() and digest(path) == h, "文件摘要不符 " + relative)
        entries[relative] = path
    present = {p.resolve() for p in stage.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt"}
    check(present == {p for rel, p in entries.items() if not rel.startswith("..")}, "版本目录的文件与摘要清单不一致")
    check(all(stage / n in entries.values() for n in OWN), "缺少版本文件")
    check(all(f.resolve() in entries.values() for f in frozen_files(stage.parent.parent)), "摘要清单未覆盖全部冻结输入")


# ---------------------------------------------------------------- inputs


def load(stage, ex):
    rr = ex / "regression_review"
    specs = []
    for name, folder in sorted(REVISION_FILE.items()):
        p = rr / folder / "maintainer" / (name + ".json")
        j = read(p)
        # The specification names the question and the patch digest; the revision is the suffix of its file name.
        check(j["a_id"] == name.rsplit("-", 1)[0] and digest(rr / folder / "maintainer" / (name + ".patch")) == j["patch"], "维护修订的说明或补丁 " + name)
        specs.append(dict(name=name, folder=folder, spec=j, spec_digest=digest(p)))
    listed = {(rr / d / "maintainer" / (n + e)).resolve() for n, d in REVISION_FILE.items() for e in (".json", ".patch")}
    check({p.resolve() for p in rr.glob("P5.*/maintainer/*-r[0-9].*") if p.suffix in (".json", ".patch")} == listed, "维护修订索引不全")
    formal, pending, links = keyed(read(stage / "formal.jsonl")), keyed(read(stage / "pending.jsonl")), keyed(read(stage / "links.jsonl"), "binding")
    c108, c95, conflicts = keyed(read(rr / "P5.108/cases.jsonl")), keyed(read(ex / "feasibility/P5.95/cases.jsonl")), keyed(read(stage / "conflicts.jsonl"))
    calibration = {}
    for s in ("P5.117", "P5.118"):
        for i, z in keyed(read(rr / s / "calibration.jsonl")).items():
            check(CALIBRATED_IN[i] == s, "校准阶段登记 " + i)
            calibration[i] = dict(z, stage=s)
    T = dict(
        formal=formal, pending=pending, links=links, conflicts=conflicts, calibration=calibration, specs=specs,
        receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), c108=c108, c95=c95,
        p95_pending=keyed(read(ex / "feasibility/P5.95/pending.jsonl")), p95_recommended=keyed(read(ex / "feasibility/P5.95/recommended.jsonl")),
        cal_csv={s: keyed(read(rr / s / "calibration.zh.csv"), "编号") for s in ("P5.117", "P5.118")},
        special=keyed(read(rr / PREV / "special.jsonl")), variants=keyed(read(rr / PREV / "variants.jsonl"), "variant"),
        special_csv=keyed(read(rr / PREV / "special.zh.csv"), "编号"), scope=read(rr / PREV / "scope.zh.csv"),
        prev=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        summaries={s: json.loads((rr / s / "summary.json").read_text(encoding="utf-8")) for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118")},
        earlier={s: dict(formal=len(keyed(read(rr / s / "formal.jsonl"))), pending=len(keyed(read(rr / s / "pending.jsonl"))),
                         receipts=len(keyed(read(rr / s / "receipts.jsonl"), "receipt"))) for s in ("P5.109", "P5.110", "P5.111")},
    )
    # Shapes the delivery relies on.
    check(len(c108) == 110 and len(c95) == 110 and set(c108) == set(c95) and len(formal) == 90 and len(pending) == 20 and not set(formal) & set(pending)
          and set(formal) | set(pending) == set(c108) and len(links) == 315, "范围：应为 110 题、90 正式、20 待办、315 项配置")
    check(set(conflicts) == set(pending) and set(calibration) | set(T["special"]) == set(pending) and not set(calibration) & set(T["special"]), "待办题的轨道划分")
    check(all(c108[i]["contract"] == c95[i]["contract"] == (formal[i] if i in formal else conflicts[i])["contract"] for i in c108), "任务摘要")
    members = {}
    for i, c in c108.items():
        members.setdefault(c["group"], []).append(i)
    check(all(sorted(c95[i]["peers"]) == sorted(members[c108[i]["group"]]) for i in c108), "隔离组成员")
    # The questions the P5.111 review deferred: each was revised and verified again under control, none is deferred now.
    T["restored"] = sorted(T["summaries"]["P5.112"]["recommended_freeze"]["deferred"])
    check(T["prev"]["recommended_freeze"]["deferred"] == [] and set(T["restored"]) == {i for v in T["prev"]["reverified_by_stage"].values() for i in v}, "复核暂缓与恢复")
    # Baseline rows carry the P5.95 fields unchanged.
    for i, r in formal.items():
        if r["stage"] == "P5.95":
            check(all(r[k] == c95[i][k] for k in ("limited", "prior_variance", "has_separate_maintenance", "peers", "reference_ordinary", "configuration_count", "target_count")), "基线行与 P5.95 逐题表不一致 " + i)
    T["members"] = members
    T["by_question"] = {i: [x for x in links.values() if x["a_id"] == i] for i in c108}
    check(all(len(v) == c108[i]["configurations"] for i, v in T["by_question"].items()), "逐绑定链接表的配置数")
    T["receipt_counts"] = {i: Counter(z["kind"] for z in T["receipts"].values() if z["a_id"] == i) for i in c108}
    return T


# ---------------------------------------------------------------- rows, derived from the frozen inputs


def review_flags(i, T):
    """The review flags of a formal question, from the P5.95 per-question table and the revision stages."""
    c, r = T["c95"][i], T["formal"][i]
    flags = []
    if i in T["restored"]:
        flags.append("restored")
    if r.get("reverified"):
        flags.append("reverified")
    if c["reference_ordinary"] == "diagnostic_hold":
        flags.append("ordinary_review")
    if c["reference_ordinary"] == "profile_flag":
        flags.append("profile_flag")
    if c["limited"]:
        flags.append("limited_coverage")
    if c["prior_variance"]:
        flags.append("prior_variance")
    if c["has_separate_maintenance"]:
        flags.append("separate_maintenance")
    if len(c["peers"]) > 1:
        flags.append("shared_group")
    return flags


def overview_rows(T):
    out = []
    for i in sorted(T["c108"]):
        c, f, links = T["c108"][i], T["formal"].get(i), T["by_question"][i]
        cal, sp = T["calibration"].get(i), T["special"].get(i)
        # An admitted question passes on every binding; a pending one does not pass on all of them.
        passed = all(x["result"] in ("pass", "historical_pass") for x in links)
        check(all(x["status"] in (("admitted", "baseline") if f else ("pending",)) for x in links) and passed == bool(f), "逐绑定记录的状态 " + i)
        out.append(dict(
            a_id=i, contract=c["contract"], package=c["package"], original_version=c["original_version"], reference_version=c["reference_version"], group=c["group"],
            goals=c["goals"], configurations=c["configurations"], status="admitted" if f else "pending", admission_stage=f["stage"] if f else None,
            repair=("reference" if f["stage"] == "P5.95" else f["candidate"]["revision"]) if f else T["conflicts"][i]["candidate"]["revision"],
            freeze=bool(f), flags=review_flags(i, T) if f else [], track="runtime" if f else ("compile_differential" if cal else "special"),
            conclusion="" if f else (cal["verdict"] if cal else sp["conclusion"]), conclusion_stage=None if f else (cal["stage"] if cal else PREV),
            receipts=sum(T["receipt_counts"][i].values()),
        ))
    return out


def admitted_rows(T):
    out = []
    for i in sorted(T["formal"]):
        r, c, links = T["formal"][i], T["c108"][i], T["by_question"][i]
        # Every admitted configuration rests on a record: a P5.95 record digest (historical_pass), or a run receipt of this environment (pass).
        check(all(x["result"] in ("pass", "historical_pass") and DIGEST.fullmatch(x["old_evidence"]) and (x["evidence"] == "historical_record") == (x["result"] == "historical_pass")
                  and (x["result"] == "historical_pass") == (x["run_receipt"] == "") and (x["run_receipt"] == "" or DIGEST.fullmatch(x["run_receipt"])) for x in links),
              "已准入配置的记录 " + i)
        evidence = Counter(x["evidence"] for x in links)
        if r["stage"] == "P5.95":
            check(r["configuration_count"] == len(links) and r["target_count"] == c["goals"] and evidence == {"historical_record": len(links)}, "基线题的配置 " + i)
            repair, ordinary = dict(kind="reference_release", revision=None, patch=None, origin=None, files=[]), dict(reference=r["reference_ordinary"], checks=r["reference_ordinary_checks"])
            review, reverified, note = None, None, r["note"] + " " + r["action"]
        else:
            k = r["candidate"]
            named = {x["binding"]: x for x in r["configurations"]}
            check(len(named) == len(links) and all(named[x["binding"]]["receipt"] == x["run_receipt"] and named[x["binding"]]["result"] == "pass" for x in links), "维护准入题的配置 " + i)
            repair = dict(kind="maintainer", revision=k["revision"], patch=k["patch"], origin=k["origin"], files=k["files"])
            ordinary = {n: r["ordinary"].get(n) for n in ("dev", "release", "frozen", "extra", "miri_profiles", "native_profiles")}
            review, reverified, note = r["review"], r.get("reverified"), r["review_note"]
        out.append(dict(
            a_id=i, contract=r["contract"], package=r["package"], original_version=c["original_version"], reference_version=c["reference_version"], group=r["group"],
            stage=r["stage"], origin="baseline" if r["stage"] == "P5.95" else "maintenance", goals=c["goals"], configurations=len(links), passed=len(links),
            evidence=dict(historical_record=evidence["historical_record"], controlled_receipt=evidence["controlled_receipt"], compat_inline=evidence["compat_inline"]),
            original_side_evidence=sorted({x["original_evidence"] for x in links}), repair=repair, ordinary=ordinary,
            review=review, reverified=reverified, flags=review_flags(i, T), receipts=sum(T["receipt_counts"][i].values()), note=note,
        ))
    return out


def rejection_text(z):
    if z is None:
        return "无法得到目标的诊断"
    return "、".join(z["codes"]) + "".join(" @ " + p for p in z.get("positions", []))


def attempted(i, T, cal):
    """What was tried on a pending question, from its frozen records."""
    k = T["conflicts"][i]
    if cal:
        h = cal["holdout"]
        return "维护修订 %s。%s 在同一环境对原版、参考版 %s 与维护修订各做一次 cargo check：%s（参考版 %s；维护修订 %s）；留出在 Miri 下参考版%s、维护修订%s。" % (
            k["sound_fix"], cal["stage"], T["c108"][i]["reference_version"], AGREEMENT[cal["differential"]], rejection_text(cal["expected_rejection"]),
            rejection_text(cal["maintenance_rejection"]), "通过" if set(h["reference_miri"]) == {"match"} else "有诊断", {"match": "通过", "diagnostic": "有诊断"}[h["maintenance_miri"]])
    sp = T["special"][i]
    if i == "A-022":
        d, t = sp["attribution"]["dependency"], sp["independent"]
        return "维护修订 %s。P5.105 两个原目标在 Miri 下仍有诊断（%d 项）。P5.119 核对版本归属：在离线依赖目录的覆盖层上只替换 %s %s 的 %s，门面不动，两个原目标通过 %d 项；独立维护版本 d1 = r0 加该依赖修订，原目标通过 %d 项、诊断 %d 项，独立普通回归三端一致（%s），%d 项行为程序与原版原生输出%s。" % (
            k["sound_fix"], sp["original"]["r0"]["diagnostic"], d["package"], d["version"], d["file"], sp["attribution"]["dependency_only"]["passed"], t["targets"]["passed"],
            t["targets"]["diagnostic"], "、".join("%s %s" % (a, v) for a, v in sorted(t["ordinary"].items())), t["behaviour"]["cases"],
            "一致" if t["behaviour"]["parity"] == "same" else "不一致")
    if i == "A-046":
        o = sp["original_criterion"]
        return "维护修订 %s。P5.106 配对记录：%d 项中 %d 项通过、%d 项越界检查中止。P5.119 补跑参考版 %s：%s。" % (
            k["sound_fix"], o["required"], o["r0_passed"], o["required"] - o["r0_passed"], sp["reference_version"],
            "；".join("%s 上%s" % (t["name"], OUTCOME_ZH.get(t["reference"], t["reference"])) for t in sp["targets"]))
    b, v = sp["in_boundary"], sp["variant"]
    return "维护修订 %s。P5.105 r0 在展开时中止；r1 改为 Clone 方案，被原适配层挡住（%s）。P5.119 补跑参考版 %s 经原适配层：%s；适配层加 T: Clone 的变体下 r1 %s、参考版 %s、原版%s。" % (
        k["sound_fix"], "、".join(b["r1_codes"]), sp["reference_version"], OUTCOME_ZH[b["reference"]], OUTCOME_ZH[v["r1"]], OUTCOME_ZH[v["reference"]], OUTCOME_ZH[v["original"]])


def backlog_rows(T):
    out = []
    for i in sorted(T["pending"]):
        p, k, c = T["pending"][i], T["conflicts"][i], T["c108"][i]
        cal, sp, links = T["calibration"].get(i), T["special"].get(i), T["by_question"][i]
        passed = sum(x["result"] == "pass" for x in links)
        check(all(x["status"] == "pending" for x in links) and passed == p["passed"] == k["candidate"]["passed"] and len(links) == p["required"] == c["configurations"]
              and p["revision"] == k["candidate"]["revision"], "待办题的配置 " + i)
        out.append(dict(
            a_id=i, contract=c["contract"], package=c["package"], group=c["group"], category=p["category"], conflict_category=k["category"],
            configurations=len(links), passed=passed, revision=k["candidate"]["revision"], patch=k["candidate"]["patch"], runtime_blocker=BLOCKER[i],
            track="compile_differential" if cal else "special", conclusion=cal["verdict"] if cal else sp["conclusion"], stage=cal["stage"] if cal else PREV,
            test_usage=k["test_usage"], why=k["why_no_sound_fix_passes"], sound_fix=k["sound_fix"], evidence=cal["note"] if cal else T["special_csv"][i]["说明"],
            attempted=attempted(i, T, cal), missing=MISSING[i], next=NEXT[i], receipts=sum(T["receipt_counts"][i].values()),
        ))
    return out


def freeze_rows(T):
    rows = []
    backlog = {x["a_id"]: x for x in backlog_rows(T)}
    for i in sorted(T["c108"]):
        f = T["formal"].get(i)
        if f:
            review = f.get("review")
            rows.append(dict(a_id=i, contract=f["contract"], in_freeze=True, source=review["source"] if review else "P5.111-review",
                             accepted=(review["stage"] or "P5.111-review") if review else "P5.111-review", flags=review_flags(i, T), reason=""))
        else:
            rows.append(dict(a_id=i, contract=T["c108"][i]["contract"], in_freeze=False, source=None, accepted=None, flags=[], reason=backlog[i]["conclusion"]))
    check(sum(r["in_freeze"] for r in rows) == T["prev"]["recommended_freeze"]["cases"] == 90, "建议冻结集应与正式集重合")
    return rows


def calibration_rows(T):
    return [T["calibration"][i] for s in ("P5.117", "P5.118") for i in sorted(T["calibration"]) if T["calibration"][i]["stage"] == s]


def variant_rows(T):
    a022 = T["special"]["A-022"]
    layers = [dict(layer=r["层"], package=r["包"], file=r["文件"], patch=r["修订依据"], note=r["说明"]) for r in T["scope"]]
    check([x["patch"] for x in layers] == [T["conflicts"]["A-022"]["candidate"]["patch"], a022["attribution"]["dependency"]["patch"]], "A-022 独立维护版本的两层修订")
    rows = [dict(name="A-022-d1", a_id="A-022", contract=T["c108"]["A-022"]["contract"], kind="independent_version", revision="d1",
                 definition="独立维护版本 d1 = r0 门面加派生依赖修订；原目标文件、原工程清单与锁、其余依赖不变。", layers=layers,
                 runs=dict(targets=a022["independent"]["targets"], ordinary=a022["independent"]["ordinary"], behaviour=a022["independent"]["behaviour"]),
                 counted=a022["counted"], comparability=a022["comparability"], note="")]
    for name in ("A-046-V1", "A-093-V1"):
        v = T["variants"][name]
        check(v["a_id"] + "-V1" == name, "变体命名 " + name)
        rows.append(dict(name=name, a_id=v["a_id"], contract=T["c108"][v["a_id"]]["contract"], kind=v["kind"], revision=None, definition=v["definition"], layers=[],
                         runs=v["runs"], counted=v["counted"], comparability="", note=v["note"]))
    check(not any(r["counted"] for r in rows), "独立维护版本与变体不得计入运行题")
    return rows


def revision_rows(T):
    """Every published maintainer revision with its standing, then every comparison arm the receipt index names."""
    selected = {i: c["candidate"] for i, c in T["formal"].items() if c.get("candidate")}
    pending = {i: c["candidate"] for i, c in T["conflicts"].items()}
    by_key = {}
    for h, z in T["receipts"].items():
        by_key.setdefault((z["a_id"], z["revision"]), Counter())[z["kind"]] += 1
    rows = []
    for s in T["specs"]:
        j, i, rev = s["spec"], s["spec"]["a_id"], s["name"].rsplit("-", 1)[1]
        chosen = selected.get(i) or pending.get(i)
        if chosen and chosen["revision"] == rev:
            status = "selected" if i in selected else "pending"
            check(chosen["patch"] == j["patch"] and chosen["result_tree"] == j["after"], "选用修订的补丁或结果树 " + s["name"])
            if i in selected:
                check(selected[i]["spec"] == s["spec_digest"], "选用修订的说明 " + s["name"])
        elif chosen and int(chosen["revision"][1:]) > int(rev[1:]):
            status = "superseded"
        else:
            # A later revision that was not taken: it does not build under the original interface.
            status = "not_buildable"
            check(i in pending and "run" not in by_key[(i, rev)], "未采用的修订 " + s["name"])
        rows.append(dict(name=s["name"], a_id=i, contract=T["c108"][i]["contract"], kind="maintainer", revision=rev, patch=j["patch"], spec=s["spec_digest"], tree=j["after"],
                         original_version=j["base"], reference_version=j["consulted"], origin=j["origin"], files=sorted(j["files"]), stage=s["folder"], status=status,
                         receipts=dict(by_key[(i, rev)]), note=j["purpose"]))
    maintainer = {(r["a_id"], r["revision"]) for r in rows}
    for (i, rev), counts in sorted(by_key.items()):
        if (i, rev) not in maintainer:
            check(rev in ARM_KIND, "未登记的对照端 " + i + " " + rev)
            rows.append(dict(name="%s-%s" % (i, rev), a_id=i, contract=T["c108"][i]["contract"], kind=ARM_KIND[rev], revision=rev, patch=None, spec=None, tree=None,
                             original_version=T["c108"][i]["original_version"], reference_version=T["c108"][i]["reference_version"], origin=None, files=[],
                             stage=ARM_STAGE[rev], status="comparison_arm", receipts=dict(counts), note=ARM_TEXT[rev]))
    return rows


def receipt_rows(T):
    return [dict(a_id=i, contract=T["c108"][i]["contract"], counts={k: T["receipt_counts"][i][k] for k in KIND_ZH}, total=sum(T["receipt_counts"][i].values())) for i in sorted(T["c108"])]


def batch_rows(T):
    S, E = T["summaries"], T["earlier"]
    new = Counter(r["stage"] for r in T["formal"].values())
    check(sum(new.values()) == 90, "新增准入按阶段的合计")
    deferred95 = sorted(i for i, c in T["c95"].items() if c["admitted_historical"] and not c["recommended"])
    check(len(deferred95) == 76 - len(T["p95_recommended"]) and set(T["p95_pending"]) == {i for i, c in T["c95"].items() if not c["admitted_historical"]}, "P5.95 的建议集与待补集")
    rows = [
        dict(stage="P5.95", new=new["P5.95"], restored=[], deferred=deferred95, pending=len(T["p95_pending"]), freeze=len(T["p95_recommended"]), calibrated=[],
             versions=[], variants=[], added=0, total=0, note="历史基线：76 题有原目标双端通过记录，独立普通检查出现诊断的 3 题建议暂缓；没有本环境的回执"),
        dict(stage="P5.109", new=new["P5.109"], restored=[], deferred=None, pending=E["P5.109"]["pending"], freeze=None, calibrated=[], versions=[], variants=[],
             added=E["P5.109"]["receipts"], total=E["P5.109"]["receipts"], note="复核 34 题待办并准入 9 题"),
        dict(stage="P5.110", new=new["P5.110"], restored=[], deferred=None, pending=E["P5.110"]["pending"], freeze=None, calibrated=[], versions=[], variants=[],
             added=E["P5.110"]["receipts"] - E["P5.109"]["receipts"], total=E["P5.110"]["receipts"], note="新修订通过原测试并准入 5 题"),
        dict(stage="P5.111", new=0, restored=[], deferred=T["restored"], pending=E["P5.111"]["pending"], freeze=90 - len(T["restored"]), calibrated=[], versions=[], variants=[],
             added=E["P5.111"]["receipts"] - E["P5.110"]["receipts"], total=E["P5.111"]["receipts"],
             note="最终总表；独立复核建议在确定参考答案前暂缓 " + "、".join(T["restored"]) + "，建议冻结 %d 题" % (90 - len(T["restored"]))),
    ]
    for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119"):
        z = S.get(s, T["prev"])  # the summary of P5.119 is the previous one
        sp = z.get("special_questions", {})
        rows.append(dict(stage=s, new=0, restored=z.get("reverified_by_stage", {}).get(s, []), deferred=z["recommended_freeze"]["deferred"], pending=z["pending"]["cases"],
                         freeze=z["recommended_freeze"]["cases"],
                         calibrated=sorted(i for i, v in T["calibration"].items() if v["stage"] == s and v["verdict"] == "calibrated"),
                         versions=sp.get("independent_versions", []), variants=sp.get("variants", []), added=z["receipt_index"]["added"], total=z["receipt_index"]["total"], note=STAGE_NOTE[s]))
    rows.append(dict(stage=STAGE, new=0, restored=[], deferred=[], pending=20, freeze=90, calibrated=[], versions=[], variants=[], added=0, total=len(T["receipts"]),
                     note="汇总交付，没有题目的状态变化"))
    # Receipt totals only grow, and the freeze count moves 73 -> 87 -> 88 -> 89 -> 90 and then stays.
    check([r["total"] for r in rows] == sorted(r["total"] for r in rows) and rows[-1]["total"] == 472, "批次统计的回执累计")
    check([r["freeze"] for r in rows if r["freeze"] is not None] == [73, 87, 87, 88, 89, 90, 90, 90, 90, 90, 90], "批次统计的建议冻结")
    return rows


def statistics(T):
    """Public statistics, recomputed from the tables; the parts P5.119 already published must not have moved."""
    links, formal, pending = list(T["links"].values()), set(T["formal"]), set(T["pending"])

    def scope(ids):
        rows = [x for x in links if x["a_id"] in ids]
        return dict(cases=len(ids), groups=len({T["c108"][i]["group"] for i in ids}), goals=sum(T["c108"][i]["goals"] for i in ids), configurations=len(rows),
                    results=dict(Counter(x["result"] for x in rows)))

    base = [r for r in T["formal"].values() if r["stage"] == "P5.95"]
    overview, adm, back, freeze, cal, var, rev, batches = (overview_rows(T), admitted_rows(T), backlog_rows(T), freeze_rows(T), calibration_rows(T), variant_rows(T), revision_rows(T), batch_rows(T))
    shared = sorted(g for g, m in T["members"].items() if any(x in formal for x in m) and any(x in pending for x in m))
    S = dict(
        stage=STAGE, date=DATE, environment=STANDARD, previous=dict(formal_cases=90, pending_cases=20, freeze=90),
        scope=scope(set(T["c108"])), formal=scope(formal), pending=scope(pending),
        formal_by_stage=dict(Counter(r["stage"] for r in T["formal"].values())), pending_by_conflict_category=dict(Counter(k["category"] for k in T["conflicts"].values())),
        evidence=dict(formal=dict(Counter(x["evidence"] for x in links if x["a_id"] in formal)), original=dict(Counter(x["original_evidence"] for x in links)),
                      pending=dict(Counter(x["evidence"] for x in links if x["a_id"] in pending))),
        recommended_freeze=dict(baseline_cases=len(base), baseline_independent_ordinary_passed=sum(r["reference_ordinary"] != "diagnostic_hold" for r in base),
                                baseline_review_flags=sorted(r["a_id"] for r in base if r["reference_ordinary"] == "diagnostic_hold"),
                                cases=sum(r["in_freeze"] for r in freeze), configurations=scope(formal)["configurations"], deferred=[], goals=scope(formal)["goals"],
                                groups=scope(formal)["groups"], restored=T["prev"]["recommended_freeze"]["restored"], results=scope(formal)["results"]),
        reverified_by_stage=T["prev"]["reverified_by_stage"], shared_groups=shared, holdout_rerun=T["prev"]["holdout_rerun"], supplementary=T["prev"]["supplementary"],
        compile_calibration=T["prev"]["compile_calibration"], special_questions=T["prev"]["special_questions"],
        receipt_index=dict(total=len(T["receipts"]), by_kind=dict(Counter(z["kind"] for z in T["receipts"].values())), added=0),
        delivery=dict(
            overview=dict(cases=len(overview), admitted=sum(r["status"] == "admitted" for r in overview), pending=sum(r["status"] == "pending" for r in overview),
                          freeze=sum(r["freeze"] for r in overview), tracks=dict(Counter(r["track"] for r in overview)), flagged=sorted(r["a_id"] for r in overview if r["flags"])),
            admitted=dict(cases=len(adm), **dict(Counter(r["origin"] for r in adm)), configurations=sum(r["configurations"] for r in adm), passed=sum(r["passed"] for r in adm),
                          evidence={k: sum(r["evidence"][k] for r in adm) for k in ("historical_record", "controlled_receipt", "compat_inline")},
                          repair=dict(Counter(r["repair"]["kind"] for r in adm)), origins=dict(Counter(r["repair"]["origin"] for r in adm if r["repair"]["origin"])),
                          reverified=sorted(r["a_id"] for r in adm if r["reverified"]),
                          review_sources=dict(Counter(r["review"]["source"] if r["review"] else "P5.111-review" for r in adm)),
                          flags=dict(Counter(f for r in adm for f in r["flags"]))),
            backlog=dict(cases=len(back), runtime_blockers=dict(Counter(r["runtime_blocker"] for r in back)), tracks=dict(Counter(r["track"] for r in back)),
                         conclusions=dict(Counter(r["conclusion"] for r in back)), configurations=sum(r["configurations"] for r in back), passed=sum(r["passed"] for r in back)),
            freeze=dict(cases=sum(r["in_freeze"] for r in freeze), left_out=[r["a_id"] for r in freeze if not r["in_freeze"]]),
            calibration=dict(questions=len(cal), targets=sum(z["targets"] for z in cal), bindings=sum(z["bindings"] for z in cal), verdicts=dict(Counter(z["verdict"] for z in cal)),
                             calibrated=sorted(z["a_id"] for z in cal if z["verdict"] == "calibrated"),
                             by_stage={s: dict(Counter(z["verdict"] for z in cal if z["stage"] == s)) for s in ("P5.117", "P5.118")}, runtime_standard_solved=[]),
            variants=dict(independent_versions=[r["name"] for r in var if r["kind"] == "independent_version"],
                          criterion_variants=[r["name"] for r in var if r["kind"] == "criterion"], interface_variants=[r["name"] for r in var if r["kind"] == "interface"],
                          counted=[r["name"] for r in var if r["counted"]]),
            revisions=dict(maintainer=sum(r["kind"] == "maintainer" for r in rev), status=dict(Counter(r["status"] for r in rev if r["kind"] == "maintainer")),
                           origins=dict(Counter(r["origin"] for r in rev if r["origin"])), arms=sum(r["kind"] != "maintainer" for r in rev),
                           arm_kinds=dict(Counter(r["kind"] for r in rev if r["kind"] != "maintainer"))),
            receipts=dict(by_question={r["a_id"]: r["total"] for r in receipt_rows(T)}),
            batches=dict(new_admitted={s: sum(r["stage"] == s for r in T["formal"].values()) for s in ("P5.95", "P5.109", "P5.110")},
                         restored=[x for s in ("P5.113", "P5.114", "P5.115") for x in T["prev"]["reverified_by_stage"][s]],
                         deferred=T["prev"]["recommended_freeze"]["deferred"], unresolved=len(pending), rows=len(batches)),
        ),
    )
    P = T["prev"]
    check(set(S) == set(P) | {"delivery"}, "统计的键")
    for k in P:
        if k not in ("stage", "date", "previous", "receipt_index"):
            check(S[k] == P[k], "统计与 %s 不一致：%s" % (PREV, k))
    check(S["receipt_index"]["total"] == P["receipt_index"]["total"] == 472 and S["receipt_index"]["by_kind"] == P["receipt_index"]["by_kind"], "统计：回执索引")
    d = S["delivery"]
    check(d["admitted"]["cases"] == 90 and d["admitted"]["configurations"] == d["admitted"]["passed"] == 256 and d["calibration"]["questions"] == 17
          and d["variants"]["counted"] == [] and d["batches"]["unresolved"] == 20 and d["batches"]["deferred"] == [], "统计：交付数量")
    return S


def limits_text(T, S):
    """The known limitations, with every number recomputed."""
    d, F, flags = S["delivery"], S["formal"], S["delivery"]["admitted"]["flags"]
    held = sorted(r["a_id"] for r in freeze_rows(T) if "ordinary_review" in r["flags"])
    return """# 已知限制

本页由 `verify.py` 与汇总表一起重算并逐字核对；数字都来自冻结输入。

## 数量

- 运行题正式准入 **%d 题**（隔离组 %d、目标 %d、配置 %d），**没有达到 110/110**。原 110 题里还有 %d 题是待办。只有原 110 道运行题全部符合原始运行准入标准时才能宣布 110/110，现在不能这样宣布。
- 建议冻结 %d 题，与正式集重合。新增准入按批次是 P5.95 基线 %d 题、P5.109 %d 题、P5.110 %d 题；独立复核暂缓的 %d 题（%s）后来修订并重新受控验证，恢复不计新增。当前暂缓 %d 题，未决 %d 题。
- 三条轨道分别统计，不相加：运行题 %d；编译差分候选 %d 道，校准入轨 %d 道；特殊题 %d 道，原判据下解决 0 道，另有独立维护版本 %d 个、变体 %d 个，都不计入运行题，也不回填原编号。
- A-075、A-078、A-082、A-119 四道编译差分题和另外 6 道缺入口题不在原 110 题内，不补入。

## 证据

- 正式集 %d 项配置里，%d 项的依据是 P5.95 的历史记录（按摘要绑定），本环境没有重新运行；其余 %d 项有受控运行回执，其中 %d 项（A-008）是兼容工具链下的配对运行。待办 %d 题的 %d 项配置都有本环境的回执。
- 回执索引 %d 份，公开表只登记摘要、状态、类别和位置，不发布 Miri 报告原文和原测试内容。公开校验通过不能代替受控核对。
- 环境：本机 nightly-aarch64-apple-darwin（rustc 1.94.0-nightly 2025-12-22，环境指纹 11df0b3c…）。历史工具链（x86_64 Linux、nightly-2025-08-01）的记录没有在本机复现。

## 复核标记

- 冻结集里 %d 题带复核标记：独立复核暂缓后恢复 %d 题，修订后重新受控验证 %d 题，独立普通检查出现过诊断 %d 题（%s），调试开关按配置分列 %d 题，独立普通检查覆盖有限 %d 题，有过其他历史行为差异 %d 题，隔离组内有多道题 %d 题。
- 这些标记不改变准入结论；使用冻结集时应连同标记一起看。

## 编译差分

- 17 道候选在 P5.117、P5.118 于同一环境用 cargo check 校准，只编译不运行。入轨 %d 道；维护修订比参考版更严 %d 道，差分一致但留出有诊断 %d 道，两端拒绝不同 %d 道，参考版受阻 %d 道，参考版无法在本环境构建 %d 道。
- 入轨只说明维护修订与参考版的拒绝一致，按 repair/COMPILE.md 的协议单独使用；这些题在运行题里仍是待办。
- A-072 的原版和参考版在本环境因 deny 级 lint 无法编译，只凭历史记录；A-057 的参考版对原目标的诊断量不到，历史记录用的是适配工程。
- A-079 的原受控案例里没有参考版在原目标上的留存记录，只有上游自带的编译失败测试；A-070 的原版 Miri 记录只有运行汇总，没有原始日志。

## 特殊题

- A-022：未定义行为在依赖 crate 的生成代码里，独立维护版本 d1 的编辑范围超出被评测库，评分接口不接受。
- A-046：参考版自己在 oob_index 上中止，原判据下 2/4；保护性中止另立变体 A-046-V1。
- A-093：原归档适配层下只有中止是健全的；加 Clone 约束的变体 A-093-V1 下 r1 通过，参考版仍中止。

## 没有做的事

- 没有运行模型，没有修复率或评分结果。
- 没有修改原始测试、检查模式、归档适配层，没有降低检查标准。
- 维护者补丁是未发布的维护候选，不代表上游项目已采纳。
""" % (
        F["cases"], F["groups"], F["goals"], F["configurations"], S["pending"]["cases"], S["recommended_freeze"]["cases"], d["batches"]["new_admitted"]["P5.95"],
        d["batches"]["new_admitted"]["P5.109"], d["batches"]["new_admitted"]["P5.110"], len(d["batches"]["restored"]), "、".join(d["batches"]["restored"]),
        len(d["batches"]["deferred"]), d["batches"]["unresolved"], d["overview"]["tracks"]["runtime"], d["overview"]["tracks"]["compile_differential"],
        d["calibration"]["verdicts"].get("calibrated", 0), d["overview"]["tracks"]["special"], len(d["variants"]["independent_versions"]),
        len(d["variants"]["criterion_variants"]) + len(d["variants"]["interface_variants"]), F["configurations"], d["admitted"]["evidence"]["historical_record"],
        d["admitted"]["evidence"]["controlled_receipt"] + d["admitted"]["evidence"]["compat_inline"], d["admitted"]["evidence"]["compat_inline"],
        S["pending"]["cases"], S["pending"]["configurations"], S["receipt_index"]["total"], len(d["overview"]["flagged"]),
        flags.get("restored", 0), flags.get("reverified", 0), flags.get("ordinary_review", 0), "、".join(held), flags.get("profile_flag", 0), flags.get("limited_coverage", 0),
        flags.get("prior_variance", 0), flags.get("shared_group", 0), d["calibration"]["verdicts"].get("calibrated", 0), d["calibration"]["verdicts"].get("maintenance_stricter", 0),
        d["calibration"]["verdicts"].get("holdout_diagnostic", 0), d["calibration"]["verdicts"].get("differential_mismatch", 0),
        d["calibration"]["verdicts"].get("reference_blocked", 0), d["calibration"]["verdicts"].get("reference_unbuildable", 0))


# ---------------------------------------------------------------- Chinese views: (headers, rows keyed by header)


def flags_zh(flags):
    return [FLAG_ZH[x] for x in FLAG_ORDER if x in flags]


def overview_view(T, rows):
    return ("编号", "任务摘要", "包", "原版", "参考版", "隔离组", "目标数", "配置数", "运行题状态", "准入阶段", "修复端", "建议冻结", "复核标记", "独立轨道", "独立结论", "结论阶段", "回执数"), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], 包=r["package"], 原版=r["original_version"], 参考版=r["reference_version"], 隔离组=r["group"], 目标数=r["goals"],
             配置数=r["configurations"], 运行题状态="正式准入" if r["status"] == "admitted" else "待办", 准入阶段=r["admission_stage"] or "—",
             修复端="参考发行版" if r["repair"] == "reference" else "维护修订 " + r["repair"], 建议冻结=r["freeze"], 复核标记=flags_zh(r["flags"]),
             独立轨道=TRACK_ZH[r["track"]], 独立结论=CONCLUSION_ZH[r["conclusion"]] if r["conclusion"] else "—", 结论阶段=r["conclusion_stage"] or "—", 回执数=r["receipts"]) for r in rows]


def admitted_view(T, rows):
    return ("编号", "任务摘要", "包", "准入阶段", "来源", "修复端", "修订", "补丁", "来源方式", "目标数", "配置数", "通过", "历史记录", "受控回执", "兼容工具链配对", "原版一侧的依据", "普通回归",
            "复核来源", "复核标记", "重新验证", "回执数", "说明"), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], 包=r["package"], 准入阶段=r["stage"], 来源="基线：参考发行版通过原目标" if r["origin"] == "baseline" else "维护准入",
             修复端="参考发行版" if r["repair"]["kind"] == "reference_release" else "维护修订", 修订=r["repair"]["revision"] or "—", 补丁=r["repair"]["patch"] or "—",
             来源方式=ORIGIN_ZH[r["repair"]["origin"]] if r["repair"]["origin"] else "—", 目标数=r["goals"], 配置数=r["configurations"], 通过=r["passed"],
             历史记录=r["evidence"]["historical_record"], 受控回执=r["evidence"]["controlled_receipt"], 兼容工具链配对=r["evidence"]["compat_inline"],
             原版一侧的依据="、".join(r["original_side_evidence"]), 普通回归=r["ordinary"], 复核来源=r["review"]["source"] if r["review"] else "P5.111-review",
             复核标记=flags_zh(r["flags"]), 重新验证="%s %s" % (r["reverified"]["stage"], r["reverified"]["revision"]) if r["reverified"] else "—",
             回执数=r["receipts"], 说明=r["note"]) for r in rows]


def backlog_view(T, rows):
    return ("编号", "任务摘要", "包", "冲突类别", "原判据下的阻塞", "独立轨道", "结论", "结论阶段", "配置数", "已通过", "原测试用法", "无健全修复的原因", "健全修复", "证据", "已尝试的处理",
            "所缺条件", "后续", "回执数"), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], 包=r["package"], 冲突类别=r["conflict_category"], 原判据下的阻塞=BLOCKER_ZH[r["runtime_blocker"]], 独立轨道=TRACK_ZH[r["track"]],
             结论=CONCLUSION_ZH[r["conclusion"]], 结论阶段=r["stage"], 配置数=r["configurations"], 已通过=r["passed"], 原测试用法=r["test_usage"], 无健全修复的原因=r["why"],
             健全修复=r["sound_fix"], 证据=r["evidence"], 已尝试的处理=r["attempted"], 所缺条件=r["missing"], 后续=r["next"], 回执数=r["receipts"]) for r in rows]


def freeze_view(T, rows):
    return ("编号", "任务摘要", "建议冻结", "接受来源", "复核标记", "未纳入的原因"), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], 建议冻结=r["in_freeze"], 接受来源=r["accepted"] or "—", 复核标记=flags_zh(r["flags"]),
             未纳入的原因=CONCLUSION_ZH[r["reason"]] if r["reason"] else "—") for r in rows]


def calibration_view(T, rows):
    zh = [dict(阶段=r["stage"], **T["cal_csv"][r["stage"]][r["a_id"]]) for r in rows]
    return ("阶段", "编号", "包", "目标数", "配置数", "原版编译", "参考版拒绝", "维护修订拒绝", "差分", "差分说明", "参考版留出Miri", "维护修订留出", "校准结论", "结论", "说明"), zh


def variants_view(T, rows):
    out = []
    for r in rows:
        if r["kind"] == "independent_version":
            t, b = r["runs"]["targets"], r["runs"]["behaviour"]
            runs = "原目标通过 %d 项、诊断 %d 项；独立普通回归 %s；行为程序 %d 项与原版原生输出%s" % (
                t["passed"], t["diagnostic"], "、".join("%s %s" % (a, v) for a, v in sorted(r["runs"]["ordinary"].items())), b["cases"], "一致" if b["parity"] == "same" else "不一致")
        else:
            def outcome(v):
                # A status such as 'pass', or one with a category such as 'diagnostic:bounds_arithmetic'; or a list of them.
                return "、".join(OUTCOME_ZH.get(x.split(":")[0], x) + ("" if ":" not in x else "（%s）" % DETAIL_ZH.get(x.split(":", 1)[1], x.split(":", 1)[1]))
                                for x in (v if isinstance(v, list) else [v]))

            runs = "；".join("%s：%s" % ({"original": "原版", "reference": "参考版", "r0": "维护修订 r0"}.get(a, a), outcome(v)) for a, v in sorted(r["runs"].items()))
        out.append(dict(名称=r["name"], 原编号=r["a_id"], 任务摘要=r["contract"], 类型=r["kind"], 定义=r["definition"], 运行结果=runs, 计入运行题=r["counted"],
                        可比性=r["comparability"] or r["note"],
                        层="；".join("%s %s %s（%s）" % (x["layer"], x["package"], x["file"], x["note"]) for x in r["layers"]) or "—"))
    return ("名称", "原编号", "任务摘要", "类型", "定义", "运行结果", "计入运行题", "可比性", "层"), out


def revisions_view(T, rows):
    return ("名称", "编号", "任务摘要", "类别", "修订", "补丁", "说明文件", "结果树", "原版", "参考版", "来源方式", "文件", "发布阶段", "状态", "回执", "说明"), [
        dict(名称=r["name"], 编号=r["a_id"], 任务摘要=r["contract"], 类别=r["kind"], 修订=r["revision"], 补丁=r["patch"] or "—", 说明文件=r["spec"] or "—",
             结果树=r["tree"] or "—", 原版=r["original_version"], 参考版=r["reference_version"], 来源方式=ORIGIN_ZH[r["origin"]] if r["origin"] else "—",
             文件=r["files"] or "—", 发布阶段=r["stage"], 状态=STATUS_ZH[r["status"]], 回执=r["receipts"], 说明=r["note"]) for r in rows]


def batches_view(T, rows):
    return ("阶段", "新增准入", "恢复", "暂缓", "未决", "建议冻结", "编译差分入轨", "独立版本", "变体", "回执新增", "回执累计", "说明"), [
        dict(阶段=r["stage"], 新增准入=r["new"], 恢复=r["restored"] or "—", 暂缓=len(r["deferred"]) if r["deferred"] is not None else "—", 未决=r["pending"],
             建议冻结=r["freeze"] if r["freeze"] is not None else "—", 编译差分入轨=r["calibrated"] or "—", 独立版本=r["versions"] or "—", 变体=r["variants"] or "—",
             回执新增=r["added"], 回执累计=r["total"], 说明=r["note"]) for r in rows]


def receipts_view(T):
    return ("编号", "任务摘要") + tuple(KIND_ZH.values()) + ("合计",), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], **{KIND_ZH[k]: v for k, v in r["counts"].items()}, 合计=r["total"]) for r in receipt_rows(T)]

VIEWS = (("overview", overview_rows, overview_view), ("admitted", admitted_rows, admitted_view), ("backlog", backlog_rows, backlog_view), ("freeze", freeze_rows, freeze_view),
         ("calibration", calibration_rows, calibration_view), ("variants", variant_rows, variants_view), ("revisions", revision_rows, revisions_view), ("batches", batch_rows, batches_view))


def tables(T):
    """Every derived file of the stage, as bytes."""
    out = {}
    for name, rows_fn, view in VIEWS:
        rows = rows_fn(T)
        heads, zh = view(T, rows)
        out[name + ".jsonl"] = jsonl_bytes(rows)
        out[name + ".zh.csv"] = csv_bytes(heads, zh)
    out["receipts.zh.csv"] = csv_bytes(*receipts_view(T))
    out["LIMITS.zh.md"] = limits_text(T, statistics(T)).encode("utf-8")
    out["summary.json"] = (json.dumps(statistics(T), ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    return out


# ---------------------------------------------------------------- checks


def label(name):
    stem = name.split(".")[0]
    return {"LIMITS": "已知限制", "summary": "统计"}.get(stem) or LABEL[stem] + ("" if name.endswith(".jsonl") else "中文表")


def check_tables(T, stage):
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    for name, data in tables(T).items():
        check((stage / name).read_bytes() == data, "%s %s 与冻结输入重算不一致" % (label(name), name))
    return dict(receipts=len(T["receipts"]))


def shape(r):
    """Kind and maintainer patch of a receipt, from its own structure."""
    if "role" in r and "miri" in r:
        return "special_run", None
    if "binding" in r and "result" in r:
        return "original" if r["source"].get("patch") is None else "run", r["source"].get("patch")
    if "side" in r and "codes" in r:
        return "build", None
    if "status" in r and "codes" in r:
        return "build", r["source"].get("patch")
    if "client" in r and "stage" in r:
        return "supplementary", r["source"].get("patch")
    if "client" in r and "ordinary" in r and r.get("series") in HOLDOUT_SERIES:
        return "holdout", r["patch"]
    if "arm" in r and r.get("kind") == "independent_positive_only":
        return "positive", None
    if "data" in r and "side" in r.get("data", {}):
        return "registered", None
    if "patch" in r and "source_tree" in r:
        return "ordinary", r["patch"]
    raise ValueError("未知回执结构 " + str(r.get("a_id")))


def check_controlled(root, T, stage, ex):
    """Read every indexed receipt back from the controlled root and tie it to its index entry; then rerun the
    controlled checks of the two stages whose registries this delivery consolidates.  `ex` is evaluation/execution."""
    folder = Path(root).expanduser().resolve()
    found = {}
    for sub in ("reference-verification", "reference-fixes/receipts", "reference-fixes/superseded", "a110-admission", "feasibility/positive", "repair-evaluation/semantic/runs"):
        base = folder / sub
        check(base.is_dir(), "受控材料不完整 " + sub)
        for name in ("result.json", "outcome.json", "record.json"):
            for p in base.rglob(name):
                if not p.is_symlink() and base in p.resolve().parents:
                    found[digest(p)] = p
    loaded, streams, counts = {}, set(), {}

    def load(h, a_id):
        check(h in found, "缺少受控回执 %s（%s）" % (h[:12], a_id))
        if h not in loaded:
            p = found[h]
            r = read(p)
            check(r.get("a_id", r.get("data", {}).get("a_id")) == a_id, "回执编号错误 " + h[:12])
            logs = r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]} if "metadata" in r else {"observed": r["result"]}
            for label, z in logs.items():
                check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "不可信的输出文件名")
                for ext in ("stdout", "stderr"):
                    log = p.with_name(label + "." + ext)
                    check(not log.is_symlink() and log.is_file() and digest(log) == z[ext], a_id + " 输出摘要不符 " + h[:12])
                    streams.add(log)
            loaded[h] = (r, p)
        return loaded[h]

    rev = {(s["spec"]["a_id"], s["spec"]["patch"]): s["name"].rsplit("-", 1)[1] for s in T["specs"]}
    for h, z in T["receipts"].items():
        r, p = load(h, z["a_id"])
        kind, patch = shape(r)
        if kind == "special_run":
            revision = r["arm"]
            check(sha((p.parent / "observed.stdout").read_bytes()) == r["miri"]["stdout"] and sha((p.parent / "observed.stderr").read_bytes()) == r["miri"]["stderr"]
                  and sha((p.parent / "native.stdout").read_bytes()) == r["native"]["stdout"] and digest(p.parent / "native.stderr") == r["native"]["stderr"], "观察文件摘要 " + h[:12])
        elif kind == "build" and patch is None:
            revision = "original" if r["side"] == "old" else "reference"
        elif kind == "build":
            revision = rev[(z["a_id"], patch)]
        elif kind == "holdout":
            revision = "r0"
        elif kind == "positive":
            revision = "reference"
        elif kind == "registered":
            revision = "reference" if r["data"]["side"] == "reference" else "original"
        else:
            revision = "original" if patch is None else rev[(z["a_id"], patch)]
        check(z["kind"] == kind and z["revision"] == revision, "回执索引的类别或修订与受控回执不一致 " + h[:12])
        counts.setdefault(z["a_id"], Counter())[kind] += 1
    check({i: dict(c) for i, c in counts.items()} == {i: dict(c) for i, c in T["receipt_counts"].items() if c}, "回执汇总与受控回执不一致")
    for s in ("P5.118", "P5.119"):
        out = subprocess.run([sys.executable, "-I", "-B", str(ex / "regression_review" / s / "verify.py"), "--controlled", str(folder)], capture_output=True, text=True)
        check(out.returncode == 0, "%s 的受控核对未通过：%s" % (s, (out.stdout + out.stderr).strip()[-300:]))
    return dict(receipts=len(loaded), streams=len(streams))


def verify(stage, repo, controlled=None):
    stage = Path(stage).resolve()
    check_manifest(stage)
    T = load(stage, stage.parent.parent)
    report = check_tables(T, stage)
    if controlled:
        report["controlled"] = check_controlled(controlled, T, stage, stage.parent.parent)
    return report


# ---------------------------------------------------------------- self-test


def edit_jsonl(p, fn, key="a_id"):
    rows = keyed(read(p), key)
    fn(rows)
    write_jsonl(p, rows.values())


def edit_json(p, fn):
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def reseal(stage):
    lines = []
    for line in (stage / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        h, relative = line.split("  ", 1)
        lines.append("%s  %s" % (h if relative.startswith("..") else digest(stage / relative), relative))
    (stage / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def run(stage, repo):
    out = subprocess.run([sys.executable, "-I", "-B", str(stage / "verify.py"), "--dir", str(stage), "--repo", str(repo)], capture_output=True, text=True)
    return out.stdout + out.stderr, out.returncode


def self_test():
    repo, ex = HERE.parents[3], HERE.parent.parent
    tmp = Path(tempfile.mkdtemp(prefix="miragent-" + STAGE.lower() + "-"))

    def text(p, a, b):
        p.write_text(p.read_text(encoding="utf-8").replace(a, b, 1), encoding="utf-8")

    cases = [
        ("总表改写", lambda d: edit_jsonl(d / "overview.jsonl", lambda rows: rows["A-020"].__setitem__("status", "admitted")), "总表 overview.jsonl"),
        ("已准入表改写", lambda d: edit_jsonl(d / "admitted.jsonl", lambda rows: rows["A-001"].__setitem__("passed", 1)), "已准入表 admitted.jsonl"),
        ("待办表改写", lambda d: edit_jsonl(d / "backlog.jsonl", lambda rows: rows["A-086"].__setitem__("conclusion", "calibrated")), "待办表 backlog.jsonl"),
        ("冻结集改写", lambda d: edit_jsonl(d / "freeze.jsonl", lambda rows: rows["A-050"]["flags"].remove("ordinary_review")), "冻结集 freeze.jsonl"),
        ("校准表改写", lambda d: edit_jsonl(d / "calibration.jsonl", lambda rows: rows["A-086"].__setitem__("verdict", "calibrated")), "编译差分校准表 calibration.jsonl"),
        ("变体计入改写", lambda d: edit_jsonl(d / "variants.jsonl", lambda rows: rows["A-046-V1"].__setitem__("counted", True), "name"), "特殊变体表 variants.jsonl"),
        ("修订索引改写", lambda d: edit_jsonl(d / "revisions.jsonl", lambda rows: rows["A-093-r1"].__setitem__("status", "selected"), "name"), "修订索引 revisions.jsonl"),
        ("回执汇总改写", lambda d: text(d / "receipts.zh.csv", ",2,2,2,", ",3,2,2,"), "回执汇总中文表 receipts.zh.csv"),
        ("批次统计改写", lambda d: edit_jsonl(d / "batches.jsonl", lambda rows: rows["P5.109"].__setitem__("new", 8), "stage"), "批次统计 batches.jsonl"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["formal"].__setitem__("cases", 110)), "统计 summary.json"),
        ("中文表改写", lambda d: text(d / "overview.zh.csv", "A-020,", "A-020x,"), "总表中文表 overview.zh.csv"),
        ("已知限制改写", lambda d: text(d / "LIMITS.zh.md", "没有达到 110/110", "已经达到 110/110"), "已知限制 LIMITS.zh.md"),
        ("正式记录改动", lambda d: edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）")), "逐字节相同"),
        ("文件改动未重新封存", lambda d: (d / "README.md").open("ab").write(b" "), "文件摘要"),
    ]
    results, clean = [], None
    for n, case in enumerate([None] + cases):
        work = tmp / ("copy-%d" % n) / "regression_review" / STAGE
        work.parent.mkdir(parents=True)
        shutil.copytree(HERE, work, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        for f in frozen_files(ex):
            target = work.parent.parent / f.relative_to(ex)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, target)
        if case:
            name, fault, expect = case
            fault(work)
            if name != "文件改动未重新封存":
                reseal(work)
        out, code = run(work, repo)
        if case is None:
            clean = code == 0
            print("隔离副本原样核对：" + (out.strip().splitlines()[-1][:70] if out.strip() else "(无输出)"))
            continue
        ok = code != 0 and expect in out
        results.append(ok)
        print("%s　%s：%s" % ("已拒绝" if ok else "未拒绝", name, out.strip().splitlines()[-1][:100] if out.strip() else "(无输出)"))
    print("自检：%d/%d 项错误被拒绝，原样副本%s。" % (sum(results), len(results), "通过" if clean else "未通过"))
    shutil.rmtree(tmp, ignore_errors=True)
    return clean and all(results)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--controlled", type=Path, help="可选，只读核对受控端的回执与输出文件")
    p.add_argument("--stats", action="store_true", help="打印由冻结输入重算的公开统计")
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟十四类错误并要求全部被拒绝")
    p.add_argument("--dir", type=Path, default=HERE, help=argparse.SUPPRESS)
    p.add_argument("--repo", type=Path, help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.self_test:
        return 0 if self_test() else 1
    try:
        stage = a.dir.resolve()
        check_manifest(stage)
        T = load(stage, stage.parent.parent)
        if a.stats:
            print(json.dumps(statistics(T), ensure_ascii=False, indent=1, sort_keys=True))
            return 0
        r = check_tables(T, stage)
        if a.controlled:
            r["controlled"] = check_controlled(a.controlled, T, stage, stage.parent.parent)
    except (ValueError, KeyError, TypeError, OSError, StopIteration, csv.Error) as exc:
        print("核对未通过", exc, file=sys.stderr)
        return 1
    d = statistics(T)["delivery"]
    s = "正式 %d 题、待办 %d 题、建议冻结 %d 题，冻结输入表与 %s 逐字节相同；已准入表 %d 题 %d 项配置都有逐绑定记录；编译差分候选 %d 道、校准入轨 %d 道；特殊题 %d 道、独立维护版本 %d 个、变体 %d 个，都不计入运行题；修订索引 %d 份维护修订、%d 个对照端；回执索引 %d 份。" % (
        d["overview"]["admitted"], d["overview"]["pending"], d["overview"]["freeze"], PREV, d["admitted"]["cases"], d["admitted"]["configurations"],
        d["calibration"]["questions"], d["calibration"]["verdicts"].get("calibrated", 0), d["overview"]["tracks"]["special"], len(d["variants"]["independent_versions"]),
        len(d["variants"]["criterion_variants"]) + len(d["variants"]["interface_variants"]), d["revisions"]["maintainer"], d["revisions"]["arms"], r["receipts"])
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件，P5.118、P5.119 的受控核对重跑通过。未重新运行原题，未运行模型。" % (r["controlled"]["receipts"], r["controlled"]["streams"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
