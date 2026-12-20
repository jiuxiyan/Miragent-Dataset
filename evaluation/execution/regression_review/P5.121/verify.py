"""Read-only checks for the P5.121 tables: A-072 measured in the build configuration of its record.

The stage changes nothing about a question's runtime status: the formal, pending, candidate, link,
control, requirement, conflict and ledger tables equal their P5.120 predecessors byte for byte, and
the consolidated delivery of P5.120 is regenerated here with one conclusion changed.  What it adds is
the measurement of A-072, the one compile-differential candidate whose original and reference
releases could not be built in P5.117:

  targets.jsonl           the three arms of the original target in the configuration the historical
                          record names: the standard nightly, RUSTFLAGS=--cap-lints=warn, cargo build;
  configurations.jsonl    the twelve receipts: four configurations by three arms;
  calibration.jsonl/.csv  the calibration row of A-072 as revised;
  history.jsonl           the historical compile-differential record this rests on;
  changes.jsonl/.csv      what moved against P5.120: the receipt index and the one conclusion.

zerocopy 0.7.30 and 0.7.31 carry deny-level lints that a recent compiler reports inside the library,
and the rejection of the reference release is a const-eval panic that only appears once the generic
function is monomorphised.  The historical record of the case was built with RUSTFLAGS=--cap-lints=warn
and cargo build, never running the binary; the same configuration is used here, in the isolated
sandbox.  The verdict of A-072 follows from the measured arms and is not presumed.

The public part recomputes every regenerated table from the frozen inputs and requires it byte for
byte; the receipt index must be the P5.120 index plus exactly the twelve receipts of this stage, and
the A-072 tables must agree with each other and with the published measurements.  --controlled reads
every indexed receipt back (the twelve in detail: logs parsed again, identities, toolchain, RUSTFLAGS,
and the historical object) and reruns the controlled check of P5.120; --self-test applies faults to an
isolated copy and each must be rejected.  No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.121/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.121/verify.py --stats
    python3 -I -B evaluation/execution/regression_review/P5.121/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.121/verify.py --self-test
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
PREV = "P5.120"
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv")
PAIRS = ("overview", "admitted", "backlog", "freeze", "calibration", "variants", "revisions", "batches")
OWN = ("README.md", "LIMITS.zh.md", "receipts.jsonl", "receipts.zh.csv", "summary.json", "verify.py", "targets.jsonl", "configurations.jsonl", "history.jsonl", "a072-calibration.jsonl", "a072-calibration.zh.csv",
       "changes.jsonl", "changes.zh.csv") + IDENTICAL + tuple(p + e for p in PAIRS for e in (".jsonl", ".zh.csv"))
LABEL = {"overview": "总表", "admitted": "已准入表", "backlog": "待办表", "freeze": "冻结集", "calibration": "编译差分校准表", "variants": "特殊变体表",
         "revisions": "修订索引", "batches": "批次统计", "receipts": "回执汇总", "targets": "三端目标表", "configurations": "配置表", "history": "历史记录", "changes": "变更清单", "a072-calibration": "A-072 校准行"}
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
                 "A-070": "P5.117", "A-072": "P5.121", "A-073": "P5.118", "A-074": "P5.118", "A-076": "P5.118", "A-079": "P5.118", "A-080": "P5.118",
                 "A-081": "P5.118", "A-083": "P5.118", "A-086": "P5.118"}
STAGE_NOTE = {"P5.112": "纠正 7 项跨修订构建引用和 4 项普通回执关联，315 项配置逐绑定可追溯", "P5.113": "A-029 的参考实现改为 r2 并重新受控验证，恢复建议冻结",
              "P5.114": "A-033 的参考实现改为 r3 并重新受控验证，恢复建议冻结", "P5.115": "A-036 的参考实现改为 r2 并重新受控验证，恢复建议冻结，建议冻结 90 题",
              "P5.116": "核对接受项的适用范围，补测 34 项约定缺口检查，数量不变", "P5.117": "9 道编译差分候选校准，5 道入轨", "P5.118": "8 道并发候选校准，5 道入轨",
              "P5.119": "三道特殊题：原判据下都未解决，另立 1 个独立维护版本与 2 个变体",
              "P5.120": "汇总交付：十张表由冻结输入重算，数量不变",
              "P5.121": "A-072 按历史记录的构建配置补量三端：原版被接受，参考版 E0080，维护修订 E0599，两端拒绝不同，数量不变"}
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
    "A-072": "参考版 0.7.31 以 E0080（编译期断言，单态化后的常量求值恐慌）拒绝，维护修订以 E0599（类型错误）在同一条语句的另一列拒绝，机制不同。所缺条件：参考版在本题上的指定拒绝规则；让维护修订复现编译期断言会改变原接口的设计。两个发行版只能按历史记录的构建配置（RUSTFLAGS=--cap-lints=warn、cargo build、不运行）构建，P5.121 已按这个配置实测。",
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
    "A-072": "无：P5.121 已按历史记录的构建配置实测，两端拒绝不同，不能入轨；原运行判据下同样不可解。",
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
# A-072: the four configurations of build121.py (toolchain, RUSTFLAGS, command), the role each receipt has in the
# index, and the measurements as published.  The historical record of the case is named by its object digest.
I = "A-072"
SIDES = ("old", "reference", "maintenance")
CAP = "--cap-lints=warn"  # RUSTFLAGS of the historical compile-differential record of A-072
CONFIGS = {"build": ("standard", CAP, "build"), "supplement/cap-2025-08-01": ("2025-08-01", CAP, "build"),
           "supplement/strict-2025-08-01": ("2025-08-01", "", "build"), "supplement/check-standard": ("standard", CAP, "check")}
ROLE = {"build": "a072_config", "supplement/cap-2025-08-01": "a072_cap", "supplement/strict-2025-08-01": "a072_strict", "supplement/check-standard": "a072_check"}
REVISION = {"old": "original", "reference": "reference", "maintenance": "r0"}
ENV121 = {"standard": STANDARD, "2025-08-01": "3e59ef85649878b663fb89bdd441a46db7621b62b22a303be769d4e8320df5b0"}
TOOLCHAIN121 = {
    "standard": dict(rustc="rustc 1.94.0-nightly (4f14395c3 2025-12-22)", cargo="cargo 1.94.0-nightly (3861f60f6 2025-12-19)",
                     binaries=dict(cargo="d83dfb1eadef2c7b452e02f8e649ae1c9a250e57d76ffe30b0ad89d309c4c9f6",
                                   rustc="79372ab01bee9c7cf29d2ae93d3e9eced66817dc78376f375b8706bc5a685289")),
    "2025-08-01": dict(rustc="rustc 1.90.0-nightly (adcb3d3b4 2025-07-31)", cargo="cargo 1.90.0-nightly (9b296973b 2025-07-25)",
                       binaries=dict(cargo="ed51b090fc8441f7684a021dbbf437046b166739febd107c1927e00a89b14a86",
                                     rustc="b4ab92c8d8170fd1c07733ddcba27817d889d24660d6b2eff3ec81d1ef5caeb8")),
}
LINTS = ["renamed_and_removed_lints", "unused_qualifications"]
# Status and codes of old, reference and maintenance, as measured in each configuration.
MEASURED = {"build": (("pass", []), ("reject", ["E0080"]), ("reject", ["E0599"])),
            "supplement/cap-2025-08-01": (("pass", []), ("reject", ["E0080"]), ("reject", ["E0599"])),
            "supplement/strict-2025-08-01": (("compiler", LINTS), ("compiler", LINTS), ("reject", ["E0599"])),
            "supplement/check-standard": (("pass", []), ("pass", []), ("reject", ["E0599"]))}
POSITION = {"reference": ["src/main.rs:8:20"], "maintenance": ["src/main.rs:8:27"]}  # in the original target
HISTORY = dict(a_id=I, member="evidence/compile-differential/formal/compile-differential-summary.json",
               object="81655d014feab803a9aaff687f872f09d774adb6fe1853ee3f8da27ac4ec9a58", status="PASS_B161_COMPILE_DIFFERENTIAL_3_ROUNDS",
               build_command="cargo build --offline --locked (RUSTFLAGS=--cap-lints=warn)", rustflags="--cap-lints=warn", rounds=3, invocations=12,
               jobs_per_round=4, native_binary_executed=False, all_matches_expectation=True)
# The four harnesses of the historical record: the return code each round gave, and the expectation it is named by.
EXPECT = {"compile_escape_vulnerable": 0, "compile_escape_fixed": 101, "compile_legal_vulnerable": 0, "compile_legal_fixed": 0}
HARNESS = {"compile_escape_vulnerable": "escape_vulnerable_0.7.30", "compile_escape_fixed": "escape_fixed_0.7.31",
           "compile_legal_vulnerable": "legal_vulnerable_0.7.30", "compile_legal_fixed": "legal_fixed_0.7.31"}
# How the compile determination was made, per question: cargo check everywhere, cargo build in the record's configuration for A-072.
SPECIAL_STAGE = "P5.119"  # the three special questions keep the stage that concluded them
HOW = {I: "cargo build（RUSTFLAGS=--cap-lints=warn，历史记录的构建配置，不运行）"}
EXTRA = {I: "不带 lint 上限时两个发行版在两个工具链下都编不过；用 cargo check 时参考版通过，E0080 只在构建时出现。"}
CHANGED = "A-072 的校准结论由“参考版无法在本环境构建”改为“两端拒绝不同”：按历史记录的构建配置实测后仍不能入轨"
NOTE = ("原版在 main.rs:8 违反 Stacked Borrows。本阶段按历史记录的构建配置实测：RUSTFLAGS=--cap-lints=warn、cargo build、不运行，标准 nightly 下原版 0.7.30 被接受，"
        "参考版 0.7.31 以 E0080（编译期断言，单态化后的常量求值恐慌）在 main.rs:8:20 拒绝，维护修订以 E0599 在 main.rs:8:27 拒绝，与历史记录一致；"
        "换成 nightly-2025-08-01 结果相同。两端机制不同，未入轨。不带 lint 上限时两个发行版都因 deny 级 lint 编不过；用 cargo check 时参考版通过，E0080 只在构建时出现。")


def frozen_files(ex):
    names = ["regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + ("receipts.jsonl", "summary.json")]
    names += ["regression_review/P5.119/%s" % n for n in (
        "summary.json", "special.jsonl", "special.zh.csv", "variants.jsonl", "variants.zh.csv", "scope.zh.csv", "a046-targets.zh.csv", "runs.jsonl")]
    names += ["regression_review/%s/%s" % (s, n) for s in ("P5.117", "P5.118") for n in ("calibration.jsonl", "calibration.zh.csv", "runtime-standard.zh.csv")]
    names += ["regression_review/P5.117/%s" % n for n in ("targets.jsonl", "behaviour.jsonl", "reference-history.jsonl")]
    names += ["regression_review/%s/summary.json" % s for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119")]
    names += ["regression_review/%s/verify.py" % s for s in ("P5.118", "P5.119", "P5.120")]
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


def one_target(rows):
    """The P5.117 target record of A-072; the registry has one row per target, so a question may have several."""
    hits = [x for x in rows if x["a_id"] == I]
    check(len(hits) == 1, "A-072 的目标记录应恰有一条")
    return hits[0]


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
    # Sixteen candidates keep their frozen P5.117 and P5.118 rows; the row of A-072 is the one this stage revises.
    calibration = {}
    for s in ("P5.117", "P5.118"):
        for i, z in keyed(read(rr / s / "calibration.jsonl")).items():
            if i != I:
                check(CALIBRATED_IN[i] == s, "校准阶段登记 " + i)
                calibration[i] = dict(z, stage=s)
    own = keyed(read(stage / "a072-calibration.jsonl"))
    check(set(own) == {I}, "本阶段只修订 A-072 的校准行")
    calibration[I] = dict(own[I], stage=STAGE)
    T = dict(
        formal=formal, pending=pending, links=links, conflicts=conflicts, calibration=calibration, specs=specs,
        receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), p_receipts=keyed(read(rr / PREV / "receipts.jsonl"), "receipt"), c108=c108, c95=c95,
        p95_pending=keyed(read(ex / "feasibility/P5.95/pending.jsonl")), p95_recommended=keyed(read(ex / "feasibility/P5.95/recommended.jsonl")),
        cal_csv={"P5.117": keyed(read(rr / "P5.117/calibration.zh.csv"), "编号"), "P5.118": keyed(read(rr / "P5.118/calibration.zh.csv"), "编号"),
                 STAGE: keyed(read(stage / "a072-calibration.zh.csv"), "编号")},
        special=keyed(read(rr / "P5.119/special.jsonl")), variants=keyed(read(rr / "P5.119/variants.jsonl"), "variant"),
        special_csv=keyed(read(rr / "P5.119/special.zh.csv"), "编号"), scope=read(rr / "P5.119/scope.zh.csv"),
        targets=keyed(read(stage / "targets.jsonl")), configurations=keyed(read(stage / "configurations.jsonl"), "name"),
        history=read(stage / "history.jsonl"), changes=read(stage / "changes.jsonl"), changes_csv=read(stage / "changes.zh.csv"),
        cal_prev=keyed(read(rr / "P5.117/calibration.jsonl"))[I], t_prev=one_target(read(rr / "P5.117/targets.jsonl")),
        behaviour={x["a_id"]: x for x in read(rr / "P5.117/behaviour.jsonl")}[I],
        hist117=[x for x in read(rr / "P5.117/reference-history.jsonl") if x["a_id"] == I],
        prev=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        summaries={s: json.loads((rr / s / "summary.json").read_text(encoding="utf-8")) for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119")},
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


# ---------------------------------------------------------------- parsing helpers of the compile track, shared with the generator


def place(file_name):
    """A diagnostic position without the temporary directory; None for a file outside the project (the standard library)."""
    if "/subject/" in file_name:
        return "subject/" + file_name.split("/subject/", 1)[1]
    if "/client/" in file_name:
        return file_name.split("/client/", 1)[1]
    return None if file_name.startswith("/") else file_name


def compiler_errors(out, meta, selector):
    """Error-level compiler messages of a `cargo --message-format=json` log, without their text.

    A const-eval panic is reported at the panic! of the standard library; the position published for it is the
    instantiation in the original target that the note following the error names."""
    root = json.loads(meta)["resolve"]["root"] if meta.strip() else None
    messages = [json.loads(line) for line in out.splitlines() if line.strip().startswith("{")]
    messages = [m for m in messages if m.get("reason") == "compiler-message"]

    def at(s):
        return place(s["file_name"]) + ":%d:%d" % (s["line_start"], s["column_start"]) if place(s["file_name"]) else None

    errors = []
    for n, m in enumerate(messages):
        d = m["message"]
        if d["level"] != "error":
            continue
        primary = [at(s) for s in d["spans"] if s["is_primary"] and at(s)]
        if not primary:
            for follow in messages[n + 1:]:
                if follow["message"]["level"] not in ("note", "help"):
                    break
                primary += [at(s) for s in follow["message"]["spans"] if s["is_primary"] and at(s) and not at(s).startswith("subject/")]
        unit = "client" if m["package_id"] == root and m["target"]["name"] == selector[1] else "harness" if m["package_id"] == root else "library"
        errors.append(dict(code=(d.get("code") or {}).get("code") or "rustc", positions=sorted(set(primary)), message=sha(d["message"].encode("utf-8")), unit=unit))
    return errors


def arm_record(result, out, meta, selector):
    """The public view of one build receipt: status, codes and errors."""
    errors = compiler_errors(out, meta, selector)
    res = json.loads(result)
    status = res["status"]
    codes = sorted({e["code"] for e in errors})
    check(status in ("pass", "reject", "compiler") and codes == res["codes"] and (status == "pass") == (not errors), "构建回执的诊断不一致")
    if status == "reject":
        check(all(e["unit"] == "client" for e in errors), "被拒绝的错误应位于原目标")
    blocked = None
    if status == "compiler":
        blocked = "library" if any(e["unit"] == "library" for e in errors) else "harness"
    return dict(status=status, codes=codes, errors=errors, blocked=blocked)


def diagnostic(arm):
    """What the compile-track rule compares: the sorted codes and the sorted positions."""
    return tuple(arm["codes"]), tuple(sorted(p for e in arm["errors"] for p in e["positions"]))


def agreement(reference, maintenance):
    """Whether the reference release and the maintainer tree reject the same target in the same way."""
    if reference["status"] == "compiler":
        return "reference_blocked" if reference["blocked"] == "harness" else "reference_unbuildable"
    if reference["status"] != "reject":
        return "reference_not_rejected"
    if maintenance["status"] != "reject":
        return "maintenance_not_rejected"
    if diagnostic(reference) == diagnostic(maintenance):
        return "exact"
    r, m = diagnostic(reference), diagnostic(maintenance)
    if r[0] == m[0] and set(r[1]) == set(m[1]) and len(maintenance["errors"]) > len(reference["errors"]):
        return "superset"
    inside = all(p.startswith("subject/") for e in reference["errors"] + maintenance["errors"] for p in e["positions"])
    if reference["codes"] == maintenance["codes"] and inside and sorted(e["message"] for e in reference["errors"]) == sorted(e["message"] for e in maintenance["errors"]):
        return "same_error_library_line"
    return "different"


def rejection(arms):
    """Codes and positions of a rejection that every arm gives, or None."""
    if not all(a["status"] == "reject" for a in arms):
        return None
    return dict(codes=sorted({c for a in arms for c in a["codes"]}), positions=sorted({p for a in arms for e in a["errors"] for p in e["positions"]}))


def verdict(rows, behaviour):
    """The calibration verdict of one question from its targets and its behaviour row (the rule of P5.117)."""
    diffs = {t["agreement"] for t in rows}
    if "different" in diffs:
        differential = "different"
    elif "reference_blocked" in diffs:
        differential = "reference_blocked"
    elif "reference_unbuildable" in diffs:
        differential = "reference_unbuildable"
    elif diffs <= {"exact", "same_error_library_line"}:
        differential = "same_error_library_line" if "same_error_library_line" in diffs else "exact"
    elif diffs <= {"exact", "same_error_library_line", "superset"}:
        differential = "superset"
    else:
        differential = "incomplete"
    old = "accepted" if all(t["arms"]["old"]["status"] == "pass" for t in rows) else "not_accepted"
    reference_miri = "match" if set(behaviour["reference"]["positive"]["status"].values()) == {"match"} else "diagnostic"
    hold = behaviour["maintenance"]["holdout"]
    if differential in ("exact", "same_error_library_line") and old == "accepted":
        return ("calibrated" if reference_miri == hold["miri"] == "match" else "holdout_diagnostic"), differential, old
    if differential == "superset" and old == "accepted" and not (reference_miri == hold["miri"] == "match"):
        return "holdout_diagnostic", differential, old
    return {"different": "differential_mismatch", "superset": "maintenance_stricter", "reference_blocked": "reference_blocked",
            "reference_unbuildable": "reference_unbuildable"}.get(differential, "incomplete"), differential, old


def target_row(T):
    """The A-072 target as measured: identity from the P5.117 record, arms from the receipts of the historical build configuration."""
    t = {k: T["t_prev"][k] for k in ("a_id", "client", "entry", "selector", "profiles", "bindings", "releases", "maintenance")}
    arms = {}
    for side in SIDES:
        row = T["configurations"]["build/" + side]
        arms[side] = dict({k: row[k] for k in ("status", "codes", "errors", "blocked", "receipt")}, lock=row["lock"])
    return dict(t, command="build", rustflags=CAP, environment=STANDARD, arms=arms, agreement=agreement(arms["reference"], arms["maintenance"]))


def calibration_row(T):
    """The revised calibration row of A-072: the P5.117 row with the measured rejection and the verdict that follows."""
    t = target_row(T)
    v, differential, old = verdict([t], T["behaviour"])
    z = dict(T["cal_prev"])
    z.update(differential=differential, expected_rejection=rejection([t["arms"]["reference"]]), maintenance_rejection=rejection([t["arms"]["maintenance"]]),
             old_compile=old, verdict=v, note=NOTE, targets=1, bindings=len(t["bindings"]))
    z["environment"] = dict(z["environment"], current=dict(z["environment"]["current"], rustflags=CAP, command="cargo build"),
                            repeated_with="nightly-2025-08-01-aarch64-apple-darwin (rustc 1.90.0-nightly adcb3d3b4 2025-07-31)")
    return z


def history_row(d):
    """The public view of the historical compile-differential summary."""
    h = dict(HISTORY)
    h["expectations"] = d["expectations"]
    h["runs"] = [dict(name=r["name"], harness=r["harness"], round=r["round"], returncode=r["returncode"], expected_returncode=r["expected_returncode"],
                      stderr=r["stderr_sha256"], matches_expectation=r["matches_expectation"]) for r in d["runs"]]
    return h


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
            conclusion="" if f else (cal["verdict"] if cal else sp["conclusion"]), conclusion_stage=None if f else (cal["stage"] if cal else SPECIAL_STAGE),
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
        return "维护修订 %s。%s 在同一环境对原版、参考版 %s 与维护修订各做一次 %s：%s（参考版 %s；维护修订 %s）；留出在 Miri 下参考版%s、维护修订%s。%s" % (
            k["sound_fix"], cal["stage"], T["c108"][i]["reference_version"], HOW.get(i, "cargo check"), AGREEMENT[cal["differential"]], rejection_text(cal["expected_rejection"]),
            rejection_text(cal["maintenance_rejection"]), "通过" if set(h["reference_miri"]) == {"match"} else "有诊断", {"match": "通过", "diagnostic": "有诊断"}[h["maintenance_miri"]],
            EXTRA.get(i, ""))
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
            track="compile_differential" if cal else "special", conclusion=cal["verdict"] if cal else sp["conclusion"], stage=cal["stage"] if cal else SPECIAL_STAGE,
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
    return [T["calibration"][i] for s in ("P5.117", "P5.118", STAGE) for i in sorted(T["calibration"]) if T["calibration"][i]["stage"] == s]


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
    S, E, P = T["summaries"], T["earlier"], T["prev"]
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
    for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119", PREV):
        z = S[s] if s in S else P
        sp = z.get("special_questions", {})
        rows.append(dict(stage=s, new=0, restored=z.get("reverified_by_stage", {}).get(s, []), deferred=z["recommended_freeze"]["deferred"], pending=z["pending"]["cases"],
                         freeze=z["recommended_freeze"]["cases"],
                         calibrated=sorted(i for i, v in T["calibration"].items() if v["stage"] == s and v["verdict"] == "calibrated"),
                         versions=sp.get("independent_versions", []), variants=sp.get("variants", []),
                         added=z["receipt_index"]["added"] if s != PREV else 0, total=len(T["p_receipts"]) if s == PREV else z["receipt_index"]["total"], note=STAGE_NOTE[s]))
    added = len(T["receipts"]) - len(T["p_receipts"])
    rows.append(dict(stage=STAGE, new=0, restored=[], deferred=[], pending=20, freeze=90, calibrated=[], versions=[], variants=[], added=added, total=len(T["receipts"]), note=STAGE_NOTE[STAGE]))
    # Receipt totals only grow; the freeze count moves 73 -> 87 -> 88 -> 89 -> 90 and then stays (P5.115 to P5.121).
    check([r["total"] for r in rows] == sorted(r["total"] for r in rows) and rows[-1]["total"] == len(T["receipts"]), "批次统计的回执累计")
    check([r["freeze"] for r in rows if r["freeze"] is not None] == [73, 87, 87, 88, 89] + [90] * 7, "批次统计的建议冻结")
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
        compile_calibration=dict(T["prev"]["compile_calibration"], cumulative=dict(Counter(z["verdict"] for z in cal))),
        special_questions=T["prev"]["special_questions"],
        receipt_index=dict(total=len(T["receipts"]), by_kind=dict(Counter(z["kind"] for z in T["receipts"].values())), added=len(T["receipts"]) - len(T["p_receipts"])),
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
                             by_stage={s: dict(Counter(z["verdict"] for z in cal if z["stage"] == s)) for s in ("P5.117", "P5.118", STAGE)}, runtime_standard_solved=[]),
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
            a072=dict(receipts=len(T["configurations"]), configurations=sorted(CONFIGS), measured={c: [s for s, _ in v] for c, v in MEASURED.items()},
                      previous=T["cal_prev"]["verdict"], verdict=T["calibration"][I]["verdict"], calibrated=[]),
        ),
    )
    P, d = T["prev"], S["delivery"]
    # Nothing moved except the calibration of A-072, the receipt index and the parts of the delivery they enter.
    moved = {"stage", "date", "previous", "receipt_index", "compile_calibration", "delivery"}
    check(set(S) == set(P), "统计的键")
    for k in P:
        if k not in moved:
            check(S[k] == P[k], "统计与 %s 不一致：%s" % (PREV, k))
    check({k: v for k, v in S["compile_calibration"].items() if k != "cumulative"} == {k: v for k, v in P["compile_calibration"].items() if k != "cumulative"}
          and set(P["delivery"]) | {"a072"} == set(d), "统计：编译差分校准")
    for k in P["delivery"]:
        if k not in ("backlog", "calibration", "receipts", "batches"):
            check(d[k] == P["delivery"][k], "统计：交付里的 %s 不应变化" % k)
    check({k: v for k, v in d["backlog"].items() if k != "conclusions"} == {k: v for k, v in P["delivery"]["backlog"].items() if k != "conclusions"}
          and {k: v for k, v in d["batches"].items() if k != "rows"} == {k: v for k, v in P["delivery"]["batches"].items() if k != "rows"}
          and d["batches"]["rows"] == P["delivery"]["batches"]["rows"] + 1, "统计：批次与待办")
    check(d["receipts"]["by_question"][I] == P["delivery"]["receipts"]["by_question"][I] + len(T["configurations"])
          and {k: v for k, v in d["receipts"]["by_question"].items() if k != I} == {k: v for k, v in P["delivery"]["receipts"]["by_question"].items() if k != I}, "统计：逐题回执")
    check(d["calibration"]["verdicts"] == S["compile_calibration"]["cumulative"] and d["calibration"]["calibrated"] == P["delivery"]["calibration"]["calibrated"]
          and d["a072"]["verdict"] == T["calibration"][I]["verdict"] and d["a072"]["previous"] == T["cal_prev"]["verdict"], "统计：A-072 的校准")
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
- 环境：本机 nightly-aarch64-apple-darwin（rustc 1.94.0-nightly 2025-12-22，环境指纹 11df0b3c…）。历史工具链（x86_64 Linux、nightly-2025-08-01）的记录没有在本机复现；A-072 的三端构建另在 nightly-2025-08-01（aarch64-apple-darwin）下复测，结果相同。

## 复核标记

- 冻结集里 %d 题带复核标记：独立复核暂缓后恢复 %d 题，修订后重新受控验证 %d 题，独立普通检查出现过诊断 %d 题（%s），调试开关按配置分列 %d 题，独立普通检查覆盖有限 %d 题，有过其他历史行为差异 %d 题，隔离组内有多道题 %d 题。
- 这些标记不改变准入结论；使用冻结集时应连同标记一起看。

## 编译差分

- 17 道候选在 P5.117、P5.118 于同一环境用 cargo check 校准（A-072 在 P5.121 按历史记录的构建配置用 cargo build 补量），只编译不运行。入轨 %d 道；维护修订比参考版更严 %d 道，差分一致但留出有诊断 %d 道，两端拒绝不同 %d 道，参考版受阻 %d 道，参考版无法在本环境构建 %d 道。
- 入轨只说明维护修订与参考版的拒绝一致，按 repair/COMPILE.md 的协议单独使用；这些题在运行题里仍是待办。
- A-072 只能按历史记录的构建配置（RUSTFLAGS=--cap-lints=warn、cargo build、不运行）构建：原版被接受，参考版以 E0080 拒绝，维护修订以 E0599 拒绝，两端拒绝不同。不带 lint 上限时两个发行版编不过；用 cargo check 时参考版通过，E0080 只在构建时出现。A-057 的参考版对原目标的诊断量不到，历史记录用的是适配工程。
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


def check_new(T, stage):
    """The A-072 tables against each other and against the published measurements; the receipts are read back under --controlled."""
    t, p = T["targets"][I], T["t_prev"]
    check({k: t[k] for k in ("a_id", "client", "entry", "selector", "profiles", "bindings", "releases", "maintenance")}
          == {k: p[k] for k in ("a_id", "client", "entry", "selector", "profiles", "bindings", "releases", "maintenance")}, "A-072 的目标身份应与 P5.117 相同")
    check(t["command"] == "build" and t["rustflags"] == CAP and t["environment"] == STANDARD and set(t["arms"]) == set(SIDES), "A-072 三端的构建配置")
    check(set(T["configurations"]) == {"%s/%s" % (c, s) for c in CONFIGS for s in SIDES}, "A-072 的配置表应覆盖四种配置的三个端")
    for name, row in sorted(T["configurations"].items()):
        config, side = name.rsplit("/", 1)
        toolchain, flags, command = CONFIGS[config]
        z = T["receipts"][row["receipt"]]
        check(row["a_id"] == I and row["name"] == name and row["config"] == config and row["side"] == side and row["client"] == t["client"] and row["selector"] == t["selector"]
              and row["toolchain"] == TOOLCHAIN121[toolchain] and row["rustflags"] == flags and row["command"] == command and row["environment"] == ENV121[toolchain]
              and z["a_id"] == I and z["kind"] == "build" and z["revision"] == REVISION[side] and z["roles"] == [ROLE[config] + "_" + side], "A-072 的配置或回执索引 " + name)
        status, codes = MEASURED[config][SIDES.index(side)]
        check((row["status"], row["codes"]) == (status, codes), "A-072 的实测结论 " + name)
        check(row["codes"] == sorted({e["code"] for e in row["errors"]}) and (row["status"] == "pass") == (not row["errors"]) and (row["status"] == "compiler") == (row["blocked"] is not None)
              and all(DIGEST.fullmatch(e["message"]) and e["unit"] in ("client", "harness", "library") for e in row["errors"]), "A-072 的诊断记录 " + name)
        # Positions are published for the target and for the library, never a path of this machine.
        check(all(not s.startswith("/") and (s.startswith("subject/") or ":" in s) and DIGEST.fullmatch(e["message"]) for e in row["errors"] for s in e["positions"]), "A-072 的位置 " + name)
        if row["status"] == "reject":
            check(sorted(e["positions"] for e in row["errors"]) == [POSITION[side]] and row["errors"][0]["unit"] == "client", "A-072 的拒绝位置 " + name)
        if row["status"] == "compiler":
            check(row["blocked"] == "library" and all(e["unit"] == "library" for e in row["errors"]), "A-072 的受阻 " + name)
    for side, arm in t["arms"].items():
        row = T["configurations"]["build/" + side]
        check({k: arm[k] for k in ("status", "codes", "errors", "blocked", "receipt", "lock")} == {k: row[k] for k in ("status", "codes", "errors", "blocked", "receipt", "lock")}, "A-072 的端与配置表不一致 " + side)
    check(t["agreement"] == agreement(t["arms"]["reference"], t["arms"]["maintenance"]) == "different", "A-072 差分结论")
    # Locks: the original and the maintainer tree keep the lock of the harness; the reference arm starts from the selection pinned for it.
    for config in CONFIGS:
        old, reference, maintenance = (T["configurations"]["%s/%s" % (config, s)] for s in SIDES)
        check(len(reference["lock"]) == 2 and all(DIGEST.fullmatch(h) for h in reference["lock"]) and old["lock"] == maintenance["lock"] == [old["lock"][0]] * 2
              and len({old["lock"][0], maintenance["lock"][0]}) == 1, "A-072 的锁 " + config)
    # The revised calibration row: the P5.117 row with the measured rejection, and the verdict that follows from it.
    z, rows = T["calibration"][I], calibration_row(T)
    check({k: z[k] for k in rows} == rows, "A-072 的校准行应由实测重算")
    check(z["holdout"] == T["cal_prev"]["holdout"] and z["package"] == T["cal_prev"]["package"] and z["verdict"] == "differential_mismatch"
          and T["cal_prev"]["verdict"] == "reference_unbuildable" and z["expected_rejection"] == dict(codes=["E0080"], positions=POSITION["reference"])
          and z["maintenance_rejection"] == dict(codes=["E0599"], positions=POSITION["maintenance"]) and z["old_compile"] == "accepted", "A-072 的校准结论")
    zh = T["cal_csv"][STAGE][I]
    check(zh["原版编译"] == "接受" and zh["参考版拒绝"] == "E0080 @ src/main.rs:8:20" and zh["维护修订拒绝"] == "E0599 @ src/main.rs:8:27" and zh["差分"] == z["differential"]
          and zh["校准结论"] == z["verdict"] and zh["说明"] == z["note"] and zh["参考版留出Miri"] == zh["维护修订留出"] == "通过", "A-072 校准中文表与记录不一致")
    # The historical record: the object it rests on, its build configuration and its twelve runs.
    check(len(T["history"]) == 1 and {k: T["history"][0][k] for k in HISTORY} == HISTORY, "历史记录的登记")
    h = T["history"][0]
    runs = h["runs"]
    check(len(runs) == h["invocations"] and h["rounds"] == 3 and h["native_binary_executed"] is False and h["all_matches_expectation"] is True
          and CAP in h["build_command"] and "cargo build" in h["build_command"]
          and len({r["name"] for r in runs}) == len(runs) and sorted({r["round"] for r in runs}) == [1, 2, 3]
          and all(r["returncode"] == r["expected_returncode"] == EXPECT[r["harness"]] and r["matches_expectation"] is True and DIGEST.fullmatch(r["stderr"]) for r in runs)
          and {r["harness"] for r in runs} == set(EXPECT) and set(h["expectations"]) == set(HARNESS.values()), "历史记录的运行")
    # The stderr the P5.117 registry cited for the reference release is one of the fixed rounds of this record.
    fixed = sorted(r["stderr"] for r in runs if r["harness"] == "compile_escape_fixed")
    check(len(fixed) == 3 and any(x["object"] in fixed for x in T["hist117"][0]["records"]), "历史记录与 P5.117 登记的对象不符")
    return dict(a072=len(T["configurations"]))


def label(name):
    stem = name.split(".")[0]
    return {"LIMITS": "已知限制", "summary": "统计"}.get(stem) or LABEL[stem] + ("" if name.endswith(".jsonl") else "中文表")


def check_tables(T, stage):
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    # Receipt index: the previous one plus exactly the twelve build receipts of this stage.
    additions = set(T["receipts"]) - set(T["p_receipts"])
    check(set(T["p_receipts"]) <= set(T["receipts"]) and all(T["receipts"][h] == T["p_receipts"][h] for h in T["p_receipts"]), "回执索引相对 " + PREV + " 发生变化")
    named = {row["receipt"] for row in T["configurations"].values()}
    check(additions == named and len(additions) == 12 and all(T["receipts"][h]["kind"] == "build" for h in additions), "回执索引新增应恰为本阶段的构建回执")
    report = check_new(T, stage)
    index = [x for x in T["changes"] if x["kind"] == "index_addition"]
    moved = [x for x in T["changes"] if x["kind"] == "conclusion"]
    check(all(x["a_id"] == I and x["was"] == "" and x["now"] in additions for x in index) and {x["now"] for x in index} == additions
          and moved == [dict(kind="conclusion", a_id=I, was=T["cal_prev"]["verdict"], now=T["calibration"][I]["verdict"], reason=CHANGED)], "变更清单与回执索引或校准结论不一致")
    check(all(r["编号"] == x["a_id"] and r["类型"] == x["kind"] and r["原值"] == x["was"] for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    check(len(T["changes_csv"]) == len(T["changes"]) and all(r["现值"] == x["now"] and r["说明"] == x["reason"] for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    for name, data in tables(T).items():
        check((stage / name).read_bytes() == data, "%s %s 与冻结输入重算不一致" % (label(name), name))
    return dict(receipts=len(T["receipts"]), added=len(additions), **report)


def shape(r):
    """Kind and maintainer patch of a receipt, from its own structure."""
    if "role" in r and "miri" in r:
        return "special_run", None
    if "binding" in r and "result" in r:
        return "original" if r["source"].get("patch") is None else "run", r["source"].get("patch")
    if "side" in r and "codes" in r:
        return "build", r["source"].get("patch")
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
    """Read every indexed receipt back from the controlled root and tie it to its index entry; read the twelve of this
    stage and the historical object in detail; then rerun the controlled check of P5.120.  `ex` is evaluation/execution."""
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
    # The twelve receipts of this stage in detail: where they are, what they built, with which toolchain and flags, and what the logs say.
    t = T["targets"][I]
    for name, row in sorted(T["configurations"].items()):
        config, side = name.rsplit("/", 1)
        toolchain = CONFIGS[config][0]
        p = found[row["receipt"]]
        r = read(p)
        x = r["source"]
        out = p.with_name("build.stdout").read_bytes().decode("utf-8", "replace")
        meta = p.with_name("meta.stdout").read_bytes().decode("utf-8", "replace")
        check(p.parents[3] == folder / "a110-admission" / STAGE / config and p.parents[2].name == I and p.parents[1].name == side and p.parent.name == row["client"]
              and r["a_id"] == I and r["side"] == side and r["command"] == CONFIGS[config][2] and r["rustflags"] == CONFIGS[config][1]
              and r["environment"] == ENV121[toolchain] and r["toolchain"] == TOOLCHAIN121[toolchain] and r["selector"] == t["selector"], "回执位置或身份 " + name)
        rel = t["releases"]["reference" if side == "reference" else "original"]
        check(x["archive"] == rel["archive"] and x["client"] == t["client"] and x["entry"] == t["entry"], "构建所用的发行版 " + name)
        if side == "maintenance":
            # The maintainer tree starts from the original release and carries the published patch.
            check(x["patch"] == t["maintenance"]["patch"] and x["tree"] == x["compiled"] == t["maintenance"]["tree"], "维护修订的源码树或补丁 " + name)
        else:
            check(x["patch"] is None and x["tree"] == x["compiled"] == rel["tree"], "构建所用的源码树 " + name)
        if side == "reference":
            base = x["pinned_lock"] if x["lock_base"] == "pinned" else x["harness_lock"]
            check(r["logs"]["relock"]["code"] == 0 and row["lock"] == [base, x["lock"]], "参考版的依赖锁 " + name)
        else:
            check(row["lock"] == [x["lock"]] * 2 and x["lock_base"] == "harness" and x["lock"] == x["harness_lock"], "原版的依赖锁 " + name)
        check(arm_record(p.read_bytes(), out, meta, t["selector"]) == {k: row[k] for k in ("status", "codes", "errors", "blocked")}, "构建诊断 " + name)
    # The historical record the stage rests on, read back from the original controlled case.
    index = json.loads((folder / "cases" / I / "index.json").read_bytes())
    hits = [m for m in index["members"] if m["member"] == HISTORY["member"]]
    check(len(hits) == 1 and hits[0]["sha256"] == HISTORY["object"], "历史记录的登记")
    obj = folder / "objects" / HISTORY["object"][:2] / HISTORY["object"]
    check(obj.is_file() and not obj.is_symlink() and digest(obj) == HISTORY["object"], "历史对象缺失或摘要不符")
    check(history_row(read(obj)) == T["history"][0], "历史记录与受控对象不一致")
    # The 472 earlier receipts and the registries of P5.117 to P5.119, through the controlled check of P5.120.
    out = subprocess.run([sys.executable, "-I", "-B", str(ex / "regression_review" / PREV / "verify.py"), "--controlled", str(folder)], capture_output=True, text=True)
    check(out.returncode == 0, "%s 的受控核对未通过：%s" % (PREV, (out.stdout + out.stderr).strip()[-300:]))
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


def edit_rows(p, fn):
    rows = read(p)
    fn(rows)
    write_jsonl(p, rows)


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
        ("总表改写", lambda d: edit_jsonl(d / "overview.jsonl", lambda rows: rows["A-072"].__setitem__("conclusion", "calibrated")), "总表 overview.jsonl"),
        ("待办表改写", lambda d: edit_jsonl(d / "backlog.jsonl", lambda rows: rows["A-072"].__setitem__("missing", rows["A-072"]["missing"] + "（改写）")), "待办表 backlog.jsonl"),
        ("三端目标表改写", lambda d: edit_rows(d / "targets.jsonl", lambda rows: rows[0]["arms"]["reference"].__setitem__("status", "pass")), "A-072 的端与配置表不一致 reference"),
        ("配置表改写", lambda d: edit_jsonl(d / "configurations.jsonl", lambda rows: rows["build/reference"].__setitem__("rustflags", ""), "name"), "A-072 的配置或回执索引 build/reference"),
        ("实测结论改写", lambda d: edit_jsonl(d / "configurations.jsonl", lambda rows: rows["supplement/check-standard/reference"].__setitem__("status", "reject"), "name"), "A-072 的实测结论 supplement/check-standard/reference"),
        ("校准行翻转", lambda d: edit_jsonl(d / "a072-calibration.jsonl", lambda rows: rows["A-072"].__setitem__("verdict", "calibrated")), "A-072 的校准行应由实测重算"),
        ("校准表改写", lambda d: edit_jsonl(d / "calibration.jsonl", lambda rows: rows["A-072"].__setitem__("verdict", "calibrated")), "编译差分校准表 calibration.jsonl"),
        ("历史记录改写", lambda d: edit_rows(d / "history.jsonl", lambda rows: rows[0].__setitem__("object", "0" * 64)), "历史记录的登记"),
        ("变更清单改写", lambda d: edit_rows(d / "changes.jsonl", lambda rows: rows[0].__setitem__("reason", "改写")), "变更清单"),
        ("回执索引漏录", lambda d: write_jsonl(d / "receipts.jsonl", [x for x in read(d / "receipts.jsonl") if not (x["kind"] == "build" and x["a_id"] == "A-072")]), "回执索引"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["delivery"]["a072"].__setitem__("verdict", "calibrated")), "统计 summary.json"),
        ("已知限制改写", lambda d: text(d / "LIMITS.zh.md", "两端拒绝不同。不带 lint 上限", "两端拒绝相同。不带 lint 上限"), "已知限制 LIMITS.zh.md"),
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
    s = "正式 %d 题、待办 %d 题、建议冻结 %d 题，冻结输入表与 %s 逐字节相同；A-072 按历史记录的构建配置实测：原版通过，参考版以 E0080 拒绝，维护修订以 E0599 拒绝，两端拒绝不同，未入轨；17 道候选累计校准入轨 %d 道；回执索引 %d 份（新增 %d 份）。" % (
        d["overview"]["admitted"], d["overview"]["pending"], d["overview"]["freeze"], PREV, d["calibration"]["verdicts"].get("calibrated", 0), r["receipts"], r["added"])
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件，其中本阶段 12 份逐一重算，历史记录对象读回一致，P5.120 的受控核对重跑通过。未重新运行原题，未运行模型。" % (
            r["controlled"]["receipts"], r["controlled"]["streams"])
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
