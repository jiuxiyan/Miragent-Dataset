"""Read-only checks for the P5.123 tables: A-104 (rkyv) on a second toolchain.

The stage changes nothing about a question's runtime status or reference implementation: the formal, pending,
candidate, link, control, requirement, conflict and ledger tables equal their P5.122 predecessors byte for byte.
It closes the last review flag P5.95 left open.  The rkyv releases do not build under the Miri of the pinned
toolchain (cfg(miri) calls Layout::dangling_ptr, which that nightly lacks), so the independent ordinary check of
A-104 could not be attributed in P5.122.  This stage rebuilds the dated nightly of the "newer" check of P5.95 from
the same binaries and measures in the sandbox, in two lanes: `pinned` (the nightly every earlier stage used) and
`newer` (nightly-2026-05-01):

  attribution.jsonl/.csv   the three ordinary clients of A-104 on each release in the lane that can run it, and
                           where the reports point to inside the library; the rows of A-050 and A-108 are those
                           of P5.122, unchanged;
  maintenance.jsonl/.csv   the maintainer revision A-104-r1: the original target in both lanes, the ordinary
                           clients and a supplementary model client in the pinned lane, with both releases as
                           contrasts in the newer lane; the rows of A-050 and A-108 are those of P5.122;
  runs.jsonl/.csv          every receipt of this stage with its lane and status;
  revision/                the specification and the patch of A-104-r1;
  supplementary/           the supplementary client (a maintainer input, never a test);
  changes.jsonl/.csv       what moved against P5.122.

Both releases report the held-out client and the two frozen normal clients in Stacked Borrows at the same places
(the relative pointer of ArchivedVec in vec.rs, the one of ArchivedString inside the check macro of the bytecheck
dependency) and match natively and under Tree Borrows: the diagnostic is the design of the library, not introduced
by the reference repair.  The maintainer revision is a
library-only patch on the original release carrying the fix of the reference release.  It passes the original
target in both lanes; it does not remove the diagnostic, which the original release has as well.  It does not
replace the admitted reference implementation, and nothing is counted twice.

The public part recomputes every regenerated table from the frozen inputs byte for byte and the tables of this
stage from the published measurements; the receipt index must be the P5.122 index plus exactly the receipts of
this stage.  --controlled reads every indexed receipt back (the ones of this stage in detail: location, identity,
toolchain record, recorded project, registry inputs, logs parsed again with the rule of the runner, statuses and
positions; then the P5.95 records and the two rkyv releases) and reruns the controlled check of P5.122;
--self-test applies faults to an isolated copy and each must be rejected.  No test program is built or run here.

    python3 -I -B evaluation/execution/regression_review/P5.123/verify.py
    python3 -I -B evaluation/execution/regression_review/P5.123/verify.py --stats
    python3 -I -B evaluation/execution/regression_review/P5.123/verify.py --controlled ../Miragent-A120-private
    python3 -I -B evaluation/execution/regression_review/P5.123/verify.py --self-test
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
import tarfile
import tempfile
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
STAGE = HERE.name
DIGEST = re.compile(r"[a-f0-9]{64}")
STANDARD = "11df0b3cf59f49c7fca20ab136bbd760a4e5ce257a9ec3d823bd7ec0cfa5edda"
DATE = "2026-12-18"
PREV = "P5.122"
IDENTICAL = ("formal.jsonl", "pending.jsonl", "candidates.jsonl", "links.jsonl", "controls.jsonl", "requirements.csv", "conflicts.jsonl", "conflicts.zh.json", "ledger.zh.csv")
PAIRS = ("overview", "admitted", "backlog", "freeze", "calibration", "variants", "revisions", "batches")
OWN = ("README.md", "LIMITS.zh.md", "receipts.jsonl", "receipts.zh.csv", "summary.json", "verify.py", "attribution.jsonl", "attribution.zh.csv", "maintenance.jsonl",
       "maintenance.zh.csv", "runs.jsonl", "runs.zh.csv", "changes.jsonl", "changes.zh.csv", "revision/A-104-r1.json", "revision/A-104-r1.patch",
       "supplementary/rkyv_model.rs") + IDENTICAL + tuple(p + e for p in PAIRS for e in (".jsonl", ".zh.csv"))
LABEL = {"overview": "总表", "admitted": "已准入表", "backlog": "待办表", "freeze": "冻结集", "calibration": "编译差分校准表", "variants": "特殊变体表",
         "revisions": "修订索引", "batches": "批次统计", "receipts": "回执汇总", "attribution": "诊断归因表", "maintenance": "维护修订表", "runs": "本阶段回执",
         "changes": "变更清单"}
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
              "P5.121": "A-072 按历史记录的构建配置补量三端：原版被接受，参考版 E0080，维护修订 E0599，两端拒绝不同，数量不变",
              "P5.122": "三道基线题独立普通检查的诊断归因：原版在同一位置同样有诊断；A-050、A-108 的维护修订通过原目标与独立普通检查，A-104 在锁定环境里无法解释，数量不变",
              "P5.123": "A-104 换 nightly 补量：两个发行版在同一位置同样有诊断，已归因；维护修订 r1 在两个环境通过原目标，消不掉这个诊断，数量不变"}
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
    "ordinary_review": "独立普通检查出现过诊断，需复核", "ordinary_attributed": "独立普通检查的诊断已归因：原版同样有，维护修订通过", "ordinary_attributed_inherent": "独立普通检查的诊断已归因：原版同样有，是库本身的设计，维护修订消不掉", "profile_flag": "退出成功，调试开关按配置分列", "limited_coverage": "独立普通检查覆盖有限",
    "prior_variance": "有过其他历史行为差异", "separate_maintenance": "单独维护（P5.95 原字段，该表未作解释）", "shared_group": "隔离组内有多道题",
    "restored": "独立复核暂缓后恢复", "reverified": "修订后重新受控验证",
}
FLAG_ORDER = ("restored", "reverified", "ordinary_review", "ordinary_attributed", "ordinary_attributed_inherent", "profile_flag", "limited_coverage", "prior_variance", "separate_maintenance", "shared_group")
TRACK_ZH = {"runtime": "运行题", "compile_differential": "编译差分候选", "special": "特殊题"}
KIND_ZH = {"run": "运行", "build": "构建", "ordinary": "普通回归", "supplementary": "补充程序", "registered": "登记留出", "special_run": "特殊运行",
           "positive": "参考版留出", "original": "原版配对", "holdout": "留出补跑", "target": "原目标"}
STATUS_ZH = {"selected": "选用（正式集的参考实现）", "pending": "待办题的维护修订", "superseded": "已被后继修订取代", "not_buildable": "原接口下无法构建",
             "comparison_arm": "对照端", "baseline_maintenance": "基线题的维护修订：通过原目标与独立普通检查，不替换准入的参考发行版",
             "baseline_lanes": "基线题的维护修订：两个环境都通过原目标，独立普通检查仍有库里固有的诊断，不替换准入的参考发行版"}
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
# How the compile determination was made, per question: cargo check everywhere, cargo build in the record's configuration for A-072.
HOW = {"A-072": "cargo build（RUSTFLAGS=--cap-lints=warn，历史记录的构建配置，不运行）"}
EXTRA = {"A-072": "不带 lint 上限时两个发行版在两个工具链下都编不过；用 cargo check 时参考版通过，E0080 只在构建时出现。"}
SPECIAL_STAGE = "P5.119"  # the three special questions keep the stage that concluded them
# ---------------------------------------------------------------- P5.123: A-104 on a second toolchain
QUESTIONS = ("A-050", "A-104", "A-108")  # the three baseline questions of P5.122; this stage measures A-104
REVISED = {"A-104": "r1"}  # the maintainer revision this stage records
PRIOR = {"A-050": "P5.122", "A-108": "P5.122"}  # attributed in P5.122: their attribution and maintenance rows are carried unchanged
# Where the three revisions are published.  None of them is under maintainer/: the sealed verifiers of P5.120 and
# P5.121 compare every file under P5.*/maintainer/ with their own index, and the sealed verifier of P5.122 does
# the same with maintainer-baseline/.  A later stage can use neither name.
BASELINE_FILE = {"A-050-r1": "P5.122", "A-108-r1": "P5.122"}
LANE_FILE = {"A-104-r1": STAGE}
ALL_REVISIONS = dict(REVISION_FILE, **BASELINE_FILE, **LANE_FILE)
ARMS = ("old", "reference", "r1")  # the arm of a receipt: the original release, the reference release, the maintainer revision
ARM_OF = {"old": "original", "reference": "reference", "r1": "r1"}  # arm -> the revision the receipt index names
ARM_ZH = {"old": "原版", "reference": "参考版", "r1": "维护修订"}
KIND = ("target", "ordinary", "supplementary")  # the kinds of the receipts of this stage
GROUP = {"target": "targets", "ordinary": "ordinary", "supplementary": "supplementary"}  # kind -> its folder in the controlled root
LANES = ("pinned", "newer")  # the toolchain a receipt ran on
LANE_ZH = {"pinned": "锁定环境", "newer": "换 nightly"}
ROLES = ("ordinary", "public", "private")  # the held-out ordinary client and the two frozen normal clients
ROLE_ZH = {"target": "原目标", "ordinary": "留出客户端", "public": "公开回归", "private": "私有回归"}
SERIES = ("native-dev", "native-release", "sb-dev", "sb-release", "tb-dev", "tb-release")
ENGINE = {"native": "native", "sb": "miri", "tb": "miri"}
CODE = {"build": 101, "diagnostic": 1, "match": 0, "panic": 101, "pass": 0}  # the exit code of each status, as measured
UB = b"error: Undefined Behavior"
BANNER = "395a924e2d900bc7b0b6d6c8d6f5f4b1f4aea01f2f6c01269e0df95092b6c901"  # the 113-byte interpreter banner the harness strips before it compares
CHECKED = "77c2ca150b61c7330da139378ffd3940d093f1bd74a1294689345d27e15b5124"  # the fixed last line of the frozen normal clients
HELDOUT = "e9b9502faf5bd6a468ccefdb36dbc319b272dccc588ece73ace9d1d39da8e6b7"  # digest of the held-out ordinary client
EXPECTED = "77c2ca150b61c7330da139378ffd3940d093f1bd74a1294689345d27e15b5124"  # digest of the output expected of it
SELECTOR = "a4ee0316fa1804462faef322283f1304542eba04e07a0c652256b44309ce22ce"  # the digest of the selector in the link table of the original target
VERSION = {"original": "0.8.15", "reference": "0.8.16"}  # side -> the release of rkyv
P595_NEWER = {"graph": "5fcc0585c726d51a679a0cc33e86dd10fcd618fe3c2638868b9a500ff46877ac", "lock": "c9fe7f2d9082e1d8c4d9684f194a069641b57077bb893634389fba74a9ab6a77", "record": "feasibility/newer-ordinary/A-104/record.json"}  # the lock and the resolved graph of the P5.95 record in the newer nightly
LOCK = {"original": "df12843ebf81580dbae05b8cbbf03645740475eb2c655d4d9123097ff27cecd8", "reference": "c9fe7f2d9082e1d8c4d9684f194a069641b57077bb893634389fba74a9ab6a77"}  # side -> the dependency lock of the ordinary project, as P5.95 registered it
NORMAL = {"private": "e9b9502faf5bd6a468ccefdb36dbc319b272dccc588ece73ace9d1d39da8e6b7", "public": "2f0b46d082068d5ef843bf77b215016feac7f6871afb39e096afec2bec1a8df9"}  # role -> digest of the frozen normal client
TARGET = "e28af0451cd1392190eaa599d12671da58b786cae029d35ab9ac95c24a80d31e"  # digest of the original target test
MODEL = "29e4d2bc7f38d0fcafc08cdfa524049408ac47e356a5f9c28e006262c8042ae8"  # digest of the supplementary client
MODEL_FILE = {"A-104": "rkyv_model.rs"}
SLOT = "A-104-H81E-01/miri"  # the one configuration of the original target
TEST = "b094_clear_panic_double_drop"
# The status of every receipt as measured, and where each report points to inside the library ("standard_library"
# is a report whose first position lies in the sources of the toolchain).  Only the newer lane can run the releases;
# the pinned lane runs the revision alone.  What P5.122 measured in the pinned lane is carried with its row.
MEASURED = {"model": {"newer": {"old": ["panic", "panic", "panic", "panic", "panic", "panic"], "reference": ["pass", "pass", "diagnostic", "diagnostic", "pass", "pass"]}, "pinned": {"r1": ["pass", "pass", "diagnostic", "diagnostic", "pass", "pass"]}}, "ordinary": {"newer": {"old": {"ordinary": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "private": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "public": ["match", "match", "diagnostic", "diagnostic", "match", "match"]}, "reference": {"ordinary": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "private": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "public": ["match", "match", "diagnostic", "diagnostic", "match", "match"]}}, "pinned": {"r1": {"ordinary": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "private": ["match", "match", "diagnostic", "diagnostic", "match", "match"], "public": ["match", "match", "diagnostic", "diagnostic", "match", "match"]}}}, "target": {"newer": {"old": "diagnostic", "r1": "pass", "reference": "pass"}, "pinned": {"old": "build", "r1": "pass", "reference": "build"}}}
SITES = {"model": {"newer": {"old": {"native-dev": None, "native-release": None, "sb-dev": None, "sb-release": None, "tb-dev": None, "tb-release": None}, "reference": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}}, "pinned": {"r1": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}}}, "ordinary": {"newer": {"old": {"ordinary": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "private": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "public": {"native-dev": None, "native-release": None, "sb-dev": "bytecheck-0.8.2/src/lib.rs:751:30", "sb-release": "bytecheck-0.8.2/src/lib.rs:751:30", "tb-dev": None, "tb-release": None}}, "reference": {"ordinary": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "private": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "public": {"native-dev": None, "native-release": None, "sb-dev": "bytecheck-0.8.3/src/lib.rs:751:30", "sb-release": "bytecheck-0.8.3/src/lib.rs:751:30", "tb-dev": None, "tb-release": None}}}, "pinned": {"r1": {"ordinary": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "private": {"native-dev": None, "native-release": None, "sb-dev": "src/vec.rs:56:18", "sb-release": "src/vec.rs:56:18", "tb-dev": None, "tb-release": None}, "public": {"native-dev": None, "native-release": None, "sb-dev": "bytecheck-0.8.2/src/lib.rs:751:30", "sb-release": "bytecheck-0.8.2/src/lib.rs:751:30", "tb-dev": None, "tb-release": None}}}}, "target": {"newer": {"old": "standard_library", "r1": None, "reference": None}, "pinned": {"old": "src/polyfill.rs:8:16", "r1": None, "reference": "src/polyfill.rs:8:16"}}}
TOOLCHAINS = {"newer": {"binaries": {"cargo": "a7f4ee77837f1ccdcb6f6b8daa4ac1ea1eb1afa11813d98fbac0037dd9263838", "cargo-miri": "bf1a891232a53f157467819888df9720416d1226a9f78be2b560e34446ee7842", "miri": "7f07a7336358a88e71f12c3350e6a111e271477596a3156397a419d2d9ee887d", "rustc": "c456b0855e2d148f5d517952f2cb684bf0379d125d2c89b5ca16d46e56c80988", "rustdoc": "e76eaeee00bd1d93bee01aeb88c3b3ddcabcca2e349534b114d877b46084b4ba"}, "cargo": ["cargo 1.97.0-nightly (eb9b60f1f 2026-04-24)", "release: 1.97.0-nightly", "commit-hash: eb9b60f1f6604b5e022c56be31692c215b8ba11d", "commit-date: 2026-04-24", "host: aarch64-apple-darwin"], "environment": "14682ce441dc0cacba4450923a1fe024c940a82486dcdf28e3dca06f5eb46290", "host": "aarch64-apple-darwin", "lane": "newer", "miri": ["miri 0.1.0 (f53b654a88 2026-04-30)"], "previous": {"environment": "1a71dd73816f5ef73a97e094697d47d8924f43af9bb0f5dad7a806689358b297", "record": "feasibility/newer-ordinary/A-104/record.json", "same_binaries": True, "same_sysroot": False, "sysroot": "a1f936ce1a05c9957885d46dbdc5c7746159746f3a159ce3f9c74c9b7d3f12dd"}, "rustc": ["rustc 1.97.0-nightly (f53b654a8 2026-04-30)", "binary: rustc", "commit-hash: f53b654a8882fd5fc036c4ca7a4ff41ce32497a6", "commit-date: 2026-04-30", "host: aarch64-apple-darwin", "release: 1.97.0-nightly", "LLVM version: 22.1.4"], "sysroot": "5e3e2fcff1735a2e7f3c69e7769238ab37439b621857be5dd7cf1f5dcfa4e10d"}, "pinned": {"binaries": {"cargo": "d83dfb1eadef2c7b452e02f8e649ae1c9a250e57d76ffe30b0ad89d309c4c9f6", "cargo-miri": "eacb407fb9001a80d4b54aad42ced28bc9ccba64822b1a565867d8f8c79b1a1c", "miri": "2aa7d18b71a34053d316a34c977fb288d041fa04dffc551f64ea93034a74137d", "rustc": "79372ab01bee9c7cf29d2ae93d3e9eced66817dc78376f375b8706bc5a685289", "rustdoc": "7bf99e935db48ac691f26c45c23adcc0f4d0e4e31c9a11589b4da60e1fa1051d"}, "cargo": ["cargo 1.94.0-nightly (3861f60f6 2025-12-19)", "release: 1.94.0-nightly", "commit-hash: 3861f60f6b58f57524c0e7aab1f5c1ad83e35409", "commit-date: 2025-12-19", "host: aarch64-apple-darwin"], "environment": "ca09e97e467bc5387502e3145ce7c1b82800cb04fc0ab6274e9536d0d075bf2a", "host": "aarch64-apple-darwin", "lane": "pinned", "miri": "miri 0.1.0 (4f14395c37 2025-12-22)", "rustc": ["rustc 1.94.0-nightly (4f14395c3 2025-12-22)", "binary: rustc", "commit-hash: 4f14395c37db4c1be874e6b0ace6721674223c22", "commit-date: 2025-12-22", "host: aarch64-apple-darwin", "release: 1.94.0-nightly", "LLVM version: 21.1.8"], "sysroot": "bc4815a83c4cc3aa2aa8467eb1850b81a834e237b9c955e9b4bc6833488c25fd"}}  # the record of both lanes (lanes.json): binaries, versions, the Miri sysroot, their fingerprint
TARGET_PROJECT = {"original": {"lock": "5f4708b73ebfe9eb76fba66e639917977fe0e4d78da04a92ec8689b4e0bb9937", "manifest": "f373b27344cf592a421b7d05cde8b9c707d86c9a61fe0ec661363769bc4e08cf", "name": "old-clear-panic-v1", "overlays": {"Cargo.toml": "f373b27344cf592a421b7d05cde8b9c707d86c9a61fe0ec661363769bc4e08cf", "tests/b094_clear_panic_double_drop.rs": "e28af0451cd1392190eaa599d12671da58b786cae029d35ab9ac95c24a80d31e", "tests/b094_regression_lifecycle.rs": "2745b3fd7ea585edbef4233232a23a329c494ce90fe73d4df21ea4682ece3b3b"}, "own_manifest": "0d9aeba1bab74a1390736c80ee5991adb6e3c5e1c246717997215070e3cc7039"}, "reference": {"lock": "df3acbfdebdc5ffc07ab6c2bc590dfdd001c23332072a3fab990c8e5a14675ce", "manifest": "685582c39f378244d97075a7c0f79f5bdda21ed093bee52f282528c3f1e0c6c1", "name": "published-new-0.8.16-v1", "overlays": {"Cargo.toml": "685582c39f378244d97075a7c0f79f5bdda21ed093bee52f282528c3f1e0c6c1", "tests/b094_clear_panic_double_drop.rs": "e28af0451cd1392190eaa599d12671da58b786cae029d35ab9ac95c24a80d31e", "tests/b094_regression_lifecycle.rs": "2745b3fd7ea585edbef4233232a23a329c494ce90fe73d4df21ea4682ece3b3b"}, "own_manifest": "775bd177bd21d2a352447f0fc9d63a18b94478471e4239df2cb7dc174b2c32c3"}}  # side -> the recorded project of the original target
SAME_FILE = "src/vec.rs"  # the library file in which both releases report the held-out and the public client
# The rkyv files that are byte for byte the same in 0.8.15 and 0.8.16.
SAME_SOURCE = {"src/polyfill.rs": "5563c19b74091eb91b4bdf5a8e9524768467747416264112fed6e72f345521ec", "src/rel_ptr.rs": "7e3f4e73963a739f248b43a85a9548add443085169871f92905a69496e3025e6", "src/vec.rs": "4509183092630c061068939fedbb29b377dfc557b6c123cfdcbf7085c06c7c81"}
# Where the public client reports under Stacked Borrows: the check macro of the bytecheck dependency (0.8.2 with the original release
# and the revision, 0.8.3 with the reference release), the same line in both.
PUBLIC_SITE = {"old": "bytecheck-0.8.2/src/lib.rs:751:30", "r1": "bytecheck-0.8.2/src/lib.rs:751:30", "reference": "bytecheck-0.8.3/src/lib.rs:751:30"}
CONCLUSION_123 = {
    "second_ub": "原版在库内同一文件同样有诊断：另一处未定义行为，不是参考修复引入的",
    "inherent": "原版在同一位置同样有 Stacked Borrows 诊断：相对指针以字段引用为基点解析（ArchivedVec 的 as_slice、ArchivedString 的校验），是 rkyv 的设计，参考版与维护修订都消不掉",
    "uninterpretable": "锁定环境里 Miri 编译不了这个库：cfg(miri) 下调用本工具链没有的 Layout::dangling_ptr",
}
ATTRIBUTION_NOTE = {
    "A-104": "原生输出与原预期一致。锁定环境里两个发行版在 Miri 下都在 polyfill.rs:8:16 以 E0599 编译失败（P5.122 的实测）。换 nightly 的环境里，留出客户端与"
             "私有回归客户端在 Stacked Borrows 下于 vec.rs:56:18 诊断：ArchivedVec::as_slice 以字段引用为基点解相对指针；公开回归客户端在依赖 bytecheck 的校验宏里"
             "诊断（lib.rs:751:30，原版用 0.8.2、参考版用 0.8.3，同一行）：ArchivedString 的相对指针。Tree Borrows 与原生输出一致。两个发行版在同一位置同样有诊断，"
             "留出客户端的位置与 P5.95 换 nightly 的记录相同，依赖图也相同；polyfill.rs、vec.rs 与 rel_ptr.rs 在两个发行版里逐字节相同。"
             "原目标：原版在换 nightly 的环境里诊断（重复释放，报告的第一处位置在标准库的 drop_in_place），参考版通过；锁定环境里两个发行版都编译不了。"
             "诊断是库本身的设计，不是参考修复引入的，复核标记改为已归因。",
}
MAINTENANCE_NOTE = {
    "A-104": "以原版 0.8.15 为基：带上参考版 0.8.16 的 clear 修复（先清长度再逐个析构，析构里恐慌时不再二次释放）；另把 cfg(miri) 下 dangling 的写法换成等价的"
             "稳定写法，因为锁定的 nightly 没有 Layout::dangling_ptr。原目标在两个环境都通过，换 nightly 下的输出与参考版相同；独立普通检查在 Tree Borrows 与"
             "原生下一致，Stacked Borrows 下仍有两个发行版都有的诊断（vec.rs:56:18，公开回归客户端在 bytecheck 的校验宏里），那是相对指针的设计，不在本修订范围内。",
}
CHANGED = "换 nightly 补量：原版在同一位置同样有诊断，是库里相对指针的设计；复核标记由需复核改为已归因"
REVISION_REASON = "补录基线题的维护修订：原发行版上的库内补丁，带上参考版的修复；两个环境通过原目标，独立普通检查仍有库里固有的诊断；只用于归因，不替换准入的参考发行版，不计新增"
INDEX_REASON = "回执索引由 %d 份增至 %d 份，都是本阶段的回执"
STATUS_RUN = {"match": "一致", "diagnostic": "诊断", "build": "编译失败", "pass": "通过", "nonzero": "非零退出", "output_changed": "输出改变", "panic": "中止",
              "timeout": "超时", "environment": "解释器不支持", "leak": "泄漏", "review": "待复核"}
SERIES_ZH = {"native-dev": "原生 dev", "native-release": "原生 release", "sb-dev": "SB dev", "sb-release": "SB release", "tb-dev": "TB dev", "tb-release": "TB release"}

# ---------------------------------------------------------------- inputs
def frozen_files(ex):
    names = ["regression_review/%s/%s" % (PREV, n) for n in IDENTICAL + ("receipts.jsonl", "summary.json", "calibration.jsonl", "attribution.jsonl",
                                                                          "maintenance.jsonl", "admitted.jsonl", "revisions.jsonl")]
    names += ["regression_review/P5.121/%s" % n for n in ("a072-calibration.jsonl", "a072-calibration.zh.csv", "configurations.jsonl")]
    names += ["regression_review/P5.119/%s" % n for n in (
        "summary.json", "special.jsonl", "special.zh.csv", "variants.jsonl", "variants.zh.csv", "scope.zh.csv", "a046-targets.zh.csv", "runs.jsonl")]
    names += ["regression_review/%s/%s" % (s, n) for s in ("P5.117", "P5.118") for n in ("calibration.jsonl", "calibration.zh.csv", "runtime-standard.zh.csv")]
    names += ["regression_review/P5.117/%s" % n for n in ("targets.jsonl", "behaviour.jsonl", "reference-history.jsonl")]
    names += ["regression_review/%s/summary.json" % s for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119", "P5.120", "P5.121")]
    names += ["regression_review/%s/verify.py" % s for s in ("P5.118", "P5.119", "P5.120", "P5.121", "P5.122")]
    names += ["regression_review/%s/%s" % (s, n) for s in ("P5.109", "P5.110", "P5.111") for n in ("formal.jsonl", "pending.jsonl", "receipts.jsonl")]
    names += ["regression_review/P5.108/cases.jsonl", "regression_review/P5.110/candidates.jsonl", "regression_review/P5.107/revisions.jsonl",
              "feasibility/P5.95/cases.jsonl", "feasibility/P5.95/pending.jsonl", "feasibility/P5.95/recommended.jsonl"]
    names += [revision_file(ex / "regression_review", n, e).relative_to(ex).as_posix() for n in sorted(ALL_REVISIONS) for e in (".json", ".patch")]
    return [ex / n for n in names]


def revision_file(rr, name, ext):
    """The specification (or patch) of a maintainer revision: under maintainer/ of its stage, under maintainer-baseline/ for
    the two of P5.122, or under revision/ for the one of this stage."""
    return rr / ALL_REVISIONS[name] / ("maintainer-baseline" if name in BASELINE_FILE else "revision" if name in LANE_FILE else "maintainer") / (name + ext)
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
def load_inputs(stage, ex):
    """Everything a derived table of the stage rests on, except the stage's own tables."""
    rr = ex / "regression_review"
    specs = []
    for name in sorted(ALL_REVISIONS):
        p = revision_file(rr, name, ".json")
        j = read(p)
        # The specification names the question and the patch digest; the revision is the suffix of its file name.
        check(j["a_id"] == name.rsplit("-", 1)[0] and digest(revision_file(rr, name, ".patch")) == j["patch"], "维护修订的说明或补丁 " + name)
        specs.append(dict(name=name, folder=ALL_REVISIONS[name], spec=j, spec_digest=digest(p)))
    listed = {revision_file(rr, n, e).resolve() for n in ALL_REVISIONS for e in (".json", ".patch")}
    present = {p.resolve() for sub in ("maintainer", "maintainer-baseline", "revision") for p in rr.glob("P5.*/%s/*-r[0-9].*" % sub) if p.suffix in (".json", ".patch")}
    check(present == listed, "维护修订索引不全")
    formal, pending, links = keyed(read(stage / "formal.jsonl")), keyed(read(stage / "pending.jsonl")), keyed(read(stage / "links.jsonl"), "binding")
    c108, c95, conflicts = keyed(read(rr / "P5.108/cases.jsonl")), keyed(read(ex / "feasibility/P5.95/cases.jsonl")), keyed(read(stage / "conflicts.jsonl"))
    # Sixteen candidates keep their frozen P5.117 and P5.118 rows; the row of A-072 is the one P5.121 measured.
    calibration = {}
    for s in ("P5.117", "P5.118"):
        for i, z in keyed(read(rr / s / "calibration.jsonl")).items():
            if i != "A-072":
                check(CALIBRATED_IN[i] == s, "校准阶段登记 " + i)
                calibration[i] = dict(z, stage=s)
    own = keyed(read(rr / "P5.121/a072-calibration.jsonl"))
    check(set(own) == {"A-072"} and CALIBRATED_IN["A-072"] == "P5.121", "A-072 的校准行是 P5.121 实测的那一条")
    calibration["A-072"] = dict(own["A-072"], stage="P5.121")
    return dict(
        formal=formal, pending=pending, links=links, conflicts=conflicts, calibration=calibration, specs=specs,
        receipts=keyed(read(stage / "receipts.jsonl"), "receipt"), p_receipts=keyed(read(rr / PREV / "receipts.jsonl"), "receipt"), c108=c108, c95=c95,
        p95_pending=keyed(read(ex / "feasibility/P5.95/pending.jsonl")), p95_recommended=keyed(read(ex / "feasibility/P5.95/recommended.jsonl")),
        p_configurations=keyed(read(rr / "P5.121/configurations.jsonl"), "name"),
        # The stage tables of P5.122 whose rows this stage carries unchanged.
        p_attribution=keyed(read(rr / PREV / "attribution.jsonl")), p_maintenance=keyed(read(rr / PREV / "maintenance.jsonl")),
        p_admitted=keyed(read(rr / PREV / "admitted.jsonl")), p_revisions=keyed(read(rr / PREV / "revisions.jsonl"), "name"),
        cal_csv={"P5.117": keyed(read(rr / "P5.117/calibration.zh.csv"), "编号"), "P5.118": keyed(read(rr / "P5.118/calibration.zh.csv"), "编号"),
                 "P5.121": keyed(read(rr / "P5.121/a072-calibration.zh.csv"), "编号")},
        special=keyed(read(rr / "P5.119/special.jsonl")), variants=keyed(read(rr / "P5.119/variants.jsonl"), "variant"),
        special_csv=keyed(read(rr / "P5.119/special.zh.csv"), "编号"), scope=read(rr / "P5.119/scope.zh.csv"),
        prev=json.loads((rr / PREV / "summary.json").read_text(encoding="utf-8")),
        summaries={s: json.loads((rr / s / "summary.json").read_text(encoding="utf-8")) for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119", "P5.120", "P5.121")},
        earlier={s: dict(formal=len(keyed(read(rr / s / "formal.jsonl"))), pending=len(keyed(read(rr / s / "pending.jsonl"))),
                         receipts=len(keyed(read(rr / s / "receipts.jsonl"), "receipt"))) for s in ("P5.109", "P5.110", "P5.111")},
    )


def load(stage, ex):
    T = load_inputs(stage, ex)
    formal, pending, links, c108, c95, conflicts = T["formal"], T["pending"], T["links"], T["c108"], T["c95"], T["conflicts"]
    # Shapes the delivery relies on.
    check(len(c108) == 110 and len(c95) == 110 and set(c108) == set(c95) and len(formal) == 90 and len(pending) == 20 and not set(formal) & set(pending)
          and set(formal) | set(pending) == set(c108) and len(links) == 315, "范围：应为 110 题、90 正式、20 待办、315 项配置")
    check(set(conflicts) == set(pending) and set(T["calibration"]) | set(T["special"]) == set(pending) and not set(T["calibration"]) & set(T["special"]), "待办题的轨道划分")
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
    T.update(
        attribution=keyed(read(stage / "attribution.jsonl")), maintenance=keyed(read(stage / "maintenance.jsonl")),
        runs=read(stage / "runs.jsonl"), runs_csv=read(stage / "runs.zh.csv"),
        changes=read(stage / "changes.jsonl"), changes_csv=read(stage / "changes.zh.csv"),
    )
    # The three baseline questions: admitted at P5.95 on the reference release, their ordinary check held for review then.
    check(all(formal[i]["stage"] == "P5.95" and c95[i]["reference_ordinary"] == "diagnostic_hold" and not c95[i]["recommended"] for i in QUESTIONS)
          and set(T["attribution"]) == set(QUESTIONS) == set(T["p_attribution"]) and set(T["maintenance"]) == set(QUESTIONS) and set(T["p_maintenance"]) == set(PRIOR), "本阶段的三道基线题")
    T["attributed"] = sorted(set(PRIOR) | set(REVISED))
    T["stage_arms"] = {(i, a) for i in REVISED for a in ("original", "reference")}
    return T

# ---------------------------------------------------------------- rows, derived from the frozen inputs
def review_flags(i, T):
    """The review flags of a formal question, from the P5.95 per-question table and the revision stages"""
    c, r = T["c95"][i], T["formal"][i]
    flags = []
    if i in T["restored"]:
        flags.append("restored")
    if r.get("reverified"):
        flags.append("reverified")
    if c["reference_ordinary"] == "diagnostic_hold":
        # P5.122 closed the flag of its two questions; this stage closes the one of A-104, whose diagnostic is the design of the
        # library and remains under the maintainer revision.
        flags.append("ordinary_attributed" if i in PRIOR else "ordinary_attributed_inherent" if i in REVISED else "ordinary_review")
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
            # The admitted reference release is unchanged; a maintainer revision measured under control is noted beside it and does not replace it.
            maintenance = None
            if i in REVISED:
                m = MEASURED
                maintenance = dict(revision=REVISED[i], stage=STAGE, patch=next(s for s in T["specs"] if s["name"] == i + "-" + REVISED[i])["spec"]["patch"],
                                   targets="、".join(LANE_ZH[l] + " " + STATUS_RUN[m["target"][l]["r1"]] for l in LANES if "r1" in m["target"][l]),
                                   ordinary=series_zh(m["ordinary"]["pinned"]["r1"]["ordinary"]),
                                   normal="、".join(ROLE_ZH[role] + " " + series_zh(m["ordinary"]["pinned"]["r1"][role]) for role in ("public", "private")),
                                   model=series_zh(m["model"]["pinned"]["r1"]))
            elif i in PRIOR:
                # The record P5.122 published, unchanged.
                maintenance = T["p_admitted"][i]["maintenance"]
                check(maintenance["stage"] == PRIOR[i] and maintenance["revision"] == "r1" and i + "-r1" in BASELINE_FILE, "P5.122 的维护修订记录 " + i)
        else:
            k = r["candidate"]
            named = {x["binding"]: x for x in r["configurations"]}
            check(len(named) == len(links) and all(named[x["binding"]]["receipt"] == x["run_receipt"] and named[x["binding"]]["result"] == "pass" for x in links), "维护准入题的配置 " + i)
            repair = dict(kind="maintainer", revision=k["revision"], patch=k["patch"], origin=k["origin"], files=k["files"])
            ordinary = {n: r["ordinary"].get(n) for n in ("dev", "release", "frozen", "extra", "miri_profiles", "native_profiles")}
            review, reverified, note, maintenance = r["review"], r.get("reverified"), r["review_note"], None
        out.append(dict(
            a_id=i, contract=r["contract"], package=r["package"], original_version=c["original_version"], reference_version=c["reference_version"], group=r["group"],
            stage=r["stage"], origin="baseline" if r["stage"] == "P5.95" else "maintenance", goals=c["goals"], configurations=len(links), passed=len(links),
            evidence=dict(historical_record=evidence["historical_record"], controlled_receipt=evidence["controlled_receipt"], compat_inline=evidence["compat_inline"]),
            original_side_evidence=sorted({x["original_evidence"] for x in links}), repair=repair, ordinary=ordinary,
            review=review, reverified=reverified, maintenance=maintenance, flags=review_flags(i, T), receipts=sum(T["receipt_counts"][i].values()), note=note,
        ))
    # Every admitted row but the one of A-104 is the row P5.122 published.
    check(all(row == T["p_admitted"][row["a_id"]] for row in out if row["a_id"] not in REVISED), "已准入表里 P5.122 的行应保持不变")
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
    """The seventeen calibration rows as frozen: sixteen from P5.117 and P5.118, the row of A-072 from P5.121."""
    return [T["calibration"][i] for s in ("P5.117", "P5.118", "P5.121") for i in sorted(T["calibration"]) if T["calibration"][i]["stage"] == s]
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
        here = s["folder"] == STAGE and i in REVISED and REVISED[i] == rev
        if chosen and chosen["revision"] == rev:
            status = "selected" if i in selected else "pending"
            check(chosen["patch"] == j["patch"] and chosen["result_tree"] == j["after"], "选用修订的补丁或结果树 " + s["name"])
            if i in selected:
                check(selected[i]["spec"] == s["spec_digest"], "选用修订的说明 " + s["name"])
        elif chosen and int(chosen["revision"][1:]) > int(rev[1:]):
            status = "superseded"
        elif here:
            # The maintainer revision of the baseline question measured in this stage: the original target in both lanes; it does not
            # remove the diagnostic of the library and does not replace the admitted reference release.
            status = "baseline_lanes"
            m = T["maintenance"][i]
            check({k: v for k, v in by_key[(i, rev)].items() if v} == {k: v for k, v in m["receipts"].items() if v}, "基线题的维护修订 " + s["name"])
        elif i in PRIOR and s["folder"] == PRIOR[i] and i + "-" + rev in BASELINE_FILE:
            # The maintainer revision P5.122 published; its row below must be the one of P5.122.
            status = "baseline_maintenance"
        else:
            # A later revision that was not taken: it does not build under the original interface.
            status = "not_buildable"
            check(i in pending and "run" not in by_key[(i, rev)], "未采用的修订 " + s["name"])
        row = dict(name=s["name"], a_id=i, contract=T["c108"][i]["contract"], kind="maintainer", revision=rev, patch=j["patch"], spec=s["spec_digest"], tree=j["after"],
                   original_version=j["base"], reference_version=j["consulted"], origin=j["origin"], files=sorted(j["files"]), stage=s["folder"], status=status,
                   receipts=dict(by_key[(i, rev)]), note=j["purpose"])
        if not here:
            check(row == T["p_revisions"].get(s["name"]), "修订索引里 P5.122 的行应保持不变 " + s["name"])
        rows.append(row)
    maintainer = {(r["a_id"], r["revision"]) for r in rows}
    for (i, rev), counts in sorted(by_key.items()):
        if (i, rev) not in maintainer:
            check(rev in ARM_KIND, "未登记的对照端 " + i + " " + rev)
            # The original and the reference release of A-104 were measured again in this stage; every other arm keeps its row of P5.122.
            if (i, rev) in T["stage_arms"]:
                rows.append(dict(name="%s-%s" % (i, rev), a_id=i, contract=T["c108"][i]["contract"], kind=ARM_KIND[rev], revision=rev, patch=None, spec=None, tree=None,
                                 original_version=T["c108"][i]["original_version"], reference_version=T["c108"][i]["reference_version"], origin=None, files=[],
                                 stage=STAGE, status="comparison_arm", receipts=dict(counts), note=ARM_TEXT[rev] + "；P5.123 换 nightly 重新测量：独立普通检查、原目标与补充程序"))
            else:
                row = T["p_revisions"]["%s-%s" % (i, rev)]
                check(row["receipts"] == dict(counts) and row["status"] == "comparison_arm", "修订索引里 P5.122 的对照端应保持不变 " + i + " " + rev)
                rows.append(row)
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
    for s in ("P5.112", "P5.113", "P5.114", "P5.115", "P5.116", "P5.117", "P5.118", "P5.119", "P5.120", "P5.121", PREV):
        z = S[s] if s in S else P
        sp = z.get("special_questions", {})
        rows.append(dict(stage=s, new=0, restored=z.get("reverified_by_stage", {}).get(s, []), deferred=z["recommended_freeze"]["deferred"], pending=z["pending"]["cases"],
                         freeze=z["recommended_freeze"]["cases"],
                         calibrated=sorted(i for i, v in T["calibration"].items() if v["stage"] == s and v["verdict"] == "calibrated"),
                         versions=sp.get("independent_versions", []), variants=sp.get("variants", []),
                         added=z["receipt_index"]["added"], total=z["receipt_index"]["total"], note=STAGE_NOTE[s]))
    added = len(T["receipts"]) - len(T["p_receipts"])
    rows.append(dict(stage=STAGE, new=0, restored=[], deferred=[], pending=20, freeze=90, calibrated=[], versions=[], variants=[], added=added, total=len(T["receipts"]), note=STAGE_NOTE[STAGE]))
    # Receipt totals only grow; the freeze count moves 73 -> 87 -> 88 -> 89 -> 90 and then stays (P5.115 to P5.123).
    check([r["total"] for r in rows] == sorted(r["total"] for r in rows) and rows[-1]["total"] == len(T["receipts"]), "批次统计的回执累计")
    check([r["freeze"] for r in rows if r["freeze"] is not None] == [73, 87, 87, 88, 89] + [90] * 9, "批次统计的建议冻结")
    return rows
def statistics(T):
    """Public statistics, recomputed from the tables; the parts P5.122 already published must not have moved."""
    links, formal, pending = list(T["links"].values()), set(T["formal"]), set(T["pending"])

    def scope(ids):
        rows = [x for x in links if x["a_id"] in ids]
        return dict(cases=len(ids), groups=len({T["c108"][i]["group"] for i in ids}), goals=sum(T["c108"][i]["goals"] for i in ids), configurations=len(rows),
                    results=dict(Counter(x["result"] for x in rows)))

    base = [r for r in T["formal"].values() if r["stage"] == "P5.95"]
    overview, adm, back, freeze, cal, var, rev, batches = (overview_rows(T), admitted_rows(T), backlog_rows(T), freeze_rows(T), calibration_rows(T), variant_rows(T), revision_rows(T), batch_rows(T))
    shared = sorted(g for g, m in T["members"].items() if any(x in formal for x in m) and any(x in pending for x in m))
    a072, old = T["p_configurations"], T["prev"]["delivery"]["a072"]
    S = dict(
        stage=STAGE, date=DATE, environment=STANDARD, previous=dict(formal_cases=90, pending_cases=20, freeze=90),
        scope=scope(set(T["c108"])), formal=scope(formal), pending=scope(pending),
        formal_by_stage=dict(Counter(r["stage"] for r in T["formal"].values())), pending_by_conflict_category=dict(Counter(k["category"] for k in T["conflicts"].values())),
        evidence=dict(formal=dict(Counter(x["evidence"] for x in links if x["a_id"] in formal)), original=dict(Counter(x["original_evidence"] for x in links)),
                      pending=dict(Counter(x["evidence"] for x in links if x["a_id"] in pending))),
        recommended_freeze=dict(baseline_cases=len(base), baseline_independent_ordinary_passed=sum(r["reference_ordinary"] != "diagnostic_hold" for r in base),
                                baseline_review_flags=sorted(r["a_id"] for r in base if r["reference_ordinary"] == "diagnostic_hold"),
                                baseline_attributed=dict(T["prev"]["recommended_freeze"]["baseline_attributed"], **REVISED),  # question -> revision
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
                          reverified=sorted(r["a_id"] for r in adm if r["reverified"]), maintainer_revisions=sorted(r["a_id"] for r in adm if r["maintenance"]),
                          review_sources=dict(Counter(r["review"]["source"] if r["review"] else "P5.111-review" for r in adm)),
                          flags=dict(Counter(f for r in adm for f in r["flags"]))),
            backlog=dict(cases=len(back), runtime_blockers=dict(Counter(r["runtime_blocker"] for r in back)), tracks=dict(Counter(r["track"] for r in back)),
                         conclusions=dict(Counter(r["conclusion"] for r in back)), configurations=sum(r["configurations"] for r in back), passed=sum(r["passed"] for r in back)),
            freeze=dict(cases=sum(r["in_freeze"] for r in freeze), left_out=[r["a_id"] for r in freeze if not r["in_freeze"]]),
            calibration=dict(questions=len(cal), targets=sum(z["targets"] for z in cal), bindings=sum(z["bindings"] for z in cal), verdicts=dict(Counter(z["verdict"] for z in cal)),
                             calibrated=sorted(z["a_id"] for z in cal if z["verdict"] == "calibrated"),
                             by_stage={s: dict(Counter(z["verdict"] for z in cal if z["stage"] == s)) for s in ("P5.117", "P5.118", "P5.121")}, runtime_standard_solved=[]),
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
            a072=dict(stage="P5.121", receipts=len(a072), configurations=sorted({name.rsplit("/", 1)[0] for name in a072}), previous=old["previous"],
                      verdict=T["calibration"]["A-072"]["verdict"], calibrated=old["calibrated"]),
            attribution=dict(questions=len(T["attribution"]), conclusions=dict(Counter(r["conclusion"] for r in T["attribution"].values())),
                             maintenance=sorted(T["maintenance"]), still_under_review=sorted(set(QUESTIONS) - set(PRIOR) - set(REVISED)),
                             receipts=len(T["runs"]), by_kind=dict(Counter(r["kind"] for r in T["runs"])), lanes=dict(Counter(r["lane"] for r in T["runs"]))),
        ),
    )
    P, d = T["prev"], S["delivery"]
    # Nothing moved except the review flag of A-104, the receipts of A-104 and the parts they enter.
    moved = {"stage", "date", "recommended_freeze", "receipt_index", "delivery"}
    check(set(S) == set(P), "统计的键")
    for k in P:
        if k not in moved:
            check(S[k] == P[k], "统计与 %s 不一致：%s" % (PREV, k))
    check(S["date"] == DATE and {k: v for k, v in S["recommended_freeze"].items() if k != "baseline_attributed"} == {k: v for k, v in P["recommended_freeze"].items() if k != "baseline_attributed"}
          and S["recommended_freeze"]["baseline_attributed"] == dict(P["recommended_freeze"]["baseline_attributed"], **REVISED), "统计：建议冻结集只多出已归因的 A-104")
    check(S["receipt_index"]["total"] == len(T["receipts"]) and S["receipt_index"]["added"] == len(T["runs"]), "统计：回执索引")
    check(set(P["delivery"]) | {"attribution"} == set(d) and set(P["delivery"]["admitted"]) | {"maintainer_revisions"} == set(d["admitted"]), "统计：交付的键")
    for k in ("overview", "backlog", "freeze", "variants", "calibration"):
        check(d[k] == P["delivery"][k], "统计：交付里的 %s 不应变化" % k)
    check({k: v for k, v in d["admitted"].items() if k not in ("flags", "maintainer_revisions")} == {k: v for k, v in P["delivery"]["admitted"].items() if k not in ("flags", "maintainer_revisions")}
          and d["admitted"]["maintainer_revisions"] == T["attributed"]
          and d["admitted"]["flags"] == dict(Counter(P["delivery"]["admitted"]["flags"]) - Counter(ordinary_review=len(REVISED)) + Counter(ordinary_attributed_inherent=len(REVISED))),
          "统计：已准入表的复核标记")
    r, p = d["revisions"], P["delivery"]["revisions"]
    check(r["maintainer"] == p["maintainer"] + len(REVISED) and r["arms"] == p["arms"] and r["status"] == dict(Counter(p["status"]) + Counter(baseline_lanes=len(REVISED)))
          and r["origins"] == dict(Counter(p["origins"]) + Counter(s["spec"]["origin"] for s in T["specs"] if s["folder"] == STAGE))
          and r["arm_kinds"] == p["arm_kinds"], "统计：修订索引")
    moved_q = {i: sum(x["a_id"] == i for x in T["runs"]) for i in REVISED}
    check({k: v for k, v in d["receipts"]["by_question"].items() if k not in REVISED} == {k: v for k, v in P["delivery"]["receipts"]["by_question"].items() if k not in REVISED}
          and all(d["receipts"]["by_question"][i] == P["delivery"]["receipts"]["by_question"][i] + moved_q[i] for i in REVISED), "统计：逐题回执")
    check(d["batches"] == dict(P["delivery"]["batches"], rows=P["delivery"]["batches"]["rows"] + 1), "统计：批次")
    check(d["a072"] == dict(stage="P5.121", receipts=old["receipts"], configurations=old["configurations"], previous=old["previous"], verdict=old["verdict"], calibrated=old["calibrated"])
          and len(a072) == old["receipts"], "统计：A-072 的校准")
    check(d["attribution"]["questions"] == 3 and d["attribution"]["still_under_review"] == [], "统计：诊断归因")
    check(d["admitted"]["cases"] == 90 and d["admitted"]["configurations"] == d["admitted"]["passed"] == 256 and d["calibration"]["questions"] == 17
          and d["variants"]["counted"] == [] and d["batches"]["unresolved"] == 20 and d["batches"]["deferred"] == [], "统计：交付数量")
    return S
def limits_text(T, S):
    """The known limitations, with every number recomputed."""
    d, F, flags = S["delivery"], S["formal"], S["delivery"]["admitted"]["flags"]
    freeze = freeze_rows(T)
    held = sorted(r["a_id"] for r in freeze if "ordinary_review" in r["flags"])
    attributed = sorted(r["a_id"] for r in freeze if "ordinary_attributed" in r["flags"] or "ordinary_attributed_inherent" in r["flags"])
    inherent = sorted(r["a_id"] for r in freeze if "ordinary_attributed_inherent" in r["flags"])
    runs, kinds, lanes = S["delivery"]["attribution"]["receipts"], S["delivery"]["attribution"]["by_kind"], S["delivery"]["attribution"]["lanes"]
    targets = {i: m for i, m in T["maintenance"].items()}
    earlier = T["prev"]["delivery"]["attribution"]
    m = MEASURED
    return """# 已知限制

本页由 `verify.py` 与汇总表一起重算并逐字核对；数字都来自冻结输入。

## 数量

- 运行题正式准入 **%d 题**（隔离组 %d、目标 %d、配置 %d），**没有达到 110/110**。原 110 题里还有 %d 题是待办。只有原 110 道运行题全部符合原始运行准入标准时才能宣布 110/110，现在不能这样宣布。
- 建议冻结 %d 题，与正式集重合。新增准入按批次是 P5.95 基线 %d 题、P5.109 %d 题、P5.110 %d 题；独立复核暂缓的 %d 题（%s）后来修订并重新受控验证，恢复不计新增。当前暂缓 %d 题，未决 %d 题。
- 三条轨道分别统计，不相加：运行题 %d；编译差分候选 %d 道，校准入轨 %d 道；特殊题 %d 道，原判据下解决 0 道，另有独立维护版本 %d 个、变体 %d 个，都不计入运行题，也不回填原编号。
- A-075、A-078、A-082、A-119 四道编译差分题和另外 6 道缺入口题不在原 110 题内，不补入。

## 证据

- 正式集 %d 项配置里，%d 项的依据是 P5.95 的历史记录（按摘要绑定），本环境没有重新运行；其余 %d 项有受控运行回执，其中 %d 项（A-008）是兼容工具链下的配对运行。待办 %d 题的 %d 项配置都有本环境的回执。A-050、A-108 的参考发行版在 P5.122、A-104 的参考发行版在 P5.123（换 nightly）于本环境重跑了原目标并通过，但准入依据仍是历史记录，逐绑定链接表没有改。
- 回执索引 %d 份，公开表只登记摘要、状态、类别和位置，不发布 Miri 报告原文和原测试内容。公开校验通过不能代替受控核对。
- 环境：本机 nightly-aarch64-apple-darwin（rustc 1.94.0-nightly 2025-12-22，环境指纹 11df0b3c…）。历史工具链（x86_64 Linux、nightly-2025-08-01）的记录没有在本机复现；A-072 的三端构建另在 nightly-2025-08-01（aarch64-apple-darwin）下复测，结果相同。A-104 的第二条环境是 nightly-2026-05-01（rustc 1.97.0-nightly 2026-04-30，aarch64-apple-darwin）：五个工具文件的摘要与 P5.95 换 nightly 的记录相同，Miri 的标准库是重新构建的，指纹不同，所以两个发行版重新测过；结果的位置与 P5.95 的记录相同。P5.95 记录里的环境指纹（1a71dd73…）无法复算，本阶段另记两条环境的工具链记录。
- A-104 原目标的登记工程各有一份自己的锁，里面的注册表包有一部分不在 harness 的注册表里：本阶段在线 `cargo fetch --locked` 取到临时目录，逐个按锁里的校验和核对后存入受控端 `a110-admission/P5.123/inputs/`。沙箱里的运行仍然禁网。

## 复核标记

- 冻结集里 %d 题带复核标记：独立复核暂缓后恢复 %d 题，修订后重新受控验证 %d 题，独立普通检查出现过诊断且已归因 %d 题（%s；其中 %s 的诊断是库本身的设计，维护修订消不掉），仍需复核 %d 题（%s），调试开关按配置分列 %d 题，独立普通检查覆盖有限 %d 题，有过其他历史行为差异 %d 题，隔离组内有多道题 %d 题。
- 这些标记不改变准入结论；使用冻结集时应连同标记一起看。

## 基线题独立普通检查的诊断

- P5.95 的三道基线题（A-050、A-104、A-108）在独立普通检查里出现过诊断，当时没有归因。P5.122 在同一环境重测，共 %d 份回执；P5.123 补量 A-104，本阶段共 %d 份：换 nightly 的环境下原版、参考版的留出客户端与两份冻结的回归客户端 %d 份，锁定环境下维护修订的同样三个客户端 %d 份；原目标 %d 份（两个环境各三个端，每份含原生构建与 Miri 运行）；补充程序 %d 份。原生输出都与原预期一致；Miri 下的诊断或编译失败都在库内，或落在标准库的 drop_in_place。
- A-050：ArrayVec 的存储由 mem::uninitialized 构造，两个发行版都在 array.rs:13:59 读到未初始化的整数，Stacked Borrows 与 Tree Borrows 下都报。原版在原生 release 下跑补充程序时栈溢出中止。
- A-108：Chunk::force_copy 的指针来源问题只在 Stacked Borrows 下报，两个发行版是同一个函数；补充程序在 Tree Borrows 下另报原版 InlineArray 的对齐错误，参考版已修。
- A-104：两个发行版在锁定环境里都在 Miri 下以 E0599 编译失败（polyfill.rs:8:16）。换 nightly 的环境里，两个发行版的留出客户端与私有回归客户端在 Stacked Borrows 下于 vec.rs:56:18 诊断（ArchivedVec::as_slice 解相对指针），公开回归客户端在依赖 bytecheck 的校验宏里诊断（lib.rs:751:30，原版用 0.8.2、参考版用 0.8.3）；Tree Borrows 与原生输出一致，留出客户端的位置与依赖图都和 P5.95 的记录相同。原目标：原版在换 nightly 的环境里诊断（重复释放），参考版通过。复核标记改为已归因。
- 维护修订是原发行版上的库内补丁，只用于归因，不替换已准入的参考发行版，准入的参考实现没有改，不计新增。A-050-r1、A-108-r1：原目标 %d 项全部通过且输出与参考版相同，留出客户端、两份回归客户端与补充程序在原生、Stacked Borrows、Tree Borrows 下全部通过。A-104-r1：带上参考版的 clear 修复，并把 cfg(miri) 下 dangling 的写法换成等价的稳定写法；原目标在两个环境都通过（换 nightly 下输出与参考版相同），但独立普通检查在 Stacked Borrows 下仍有两个发行版都有的诊断，Tree Borrows、原生与补充程序的情况见维护修订表。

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
        flags.get("restored", 0), flags.get("reverified", 0), flags.get("ordinary_attributed", 0) + flags.get("ordinary_attributed_inherent", 0), "、".join(attributed), "、".join(inherent),
        flags.get("ordinary_review", 0), "、".join(held), flags.get("profile_flag", 0), flags.get("limited_coverage", 0), flags.get("prior_variance", 0), flags.get("shared_group", 0),
        earlier["receipts"], runs,
        len(m["ordinary"]["newer"]) * len(ROLES) * len(SERIES), len(m["ordinary"]["pinned"]) * len(ROLES) * len(SERIES), kinds["target"],
        sum(len(v) for v in m["model"].values()) * len(SERIES),
        sum(len(targets[i]["slots"]) for i in PRIOR),
        d["calibration"]["verdicts"].get("calibrated", 0), d["calibration"]["verdicts"].get("maintenance_stricter", 0),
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
            "复核来源", "复核标记", "重新验证", "维护修订", "回执数", "说明"), [
        dict(编号=r["a_id"], 任务摘要=r["contract"], 包=r["package"], 准入阶段=r["stage"], 来源="基线：参考发行版通过原目标" if r["origin"] == "baseline" else "维护准入",
             修复端="参考发行版" if r["repair"]["kind"] == "reference_release" else "维护修订", 修订=r["repair"]["revision"] or "—", 补丁=r["repair"]["patch"] or "—",
             来源方式=ORIGIN_ZH[r["repair"]["origin"]] if r["repair"]["origin"] else "—", 目标数=r["goals"], 配置数=r["configurations"], 通过=r["passed"],
             历史记录=r["evidence"]["historical_record"], 受控回执=r["evidence"]["controlled_receipt"], 兼容工具链配对=r["evidence"]["compat_inline"],
             原版一侧的依据="、".join(r["original_side_evidence"]), 普通回归=r["ordinary"], 复核来源=r["review"]["source"] if r["review"] else "P5.111-review",
             复核标记=flags_zh(r["flags"]), 重新验证="%s %s" % (r["reverified"]["stage"], r["reverified"]["revision"]) if r["reverified"] else "—",
             维护修订=("%s %s（只用于归因）：原目标 %s，留出客户端%s，回归客户端%s，补充程序%s" % (
                 r["maintenance"]["stage"], r["maintenance"]["revision"], r["maintenance"]["targets"], r["maintenance"]["ordinary"], r["maintenance"]["normal"], r["maintenance"]["model"])
                       if r["maintenance"] else "—"),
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
def settled(statuses):
    """One word for measured statuses when they all say the same."""
    kinds = sorted(set(statuses))
    return STATUS_RUN[kinds[0]] if len(kinds) == 1 else "、".join(STATUS_RUN[k] for k in kinds)


def series_zh(statuses):
    """The six series of one arm as one phrase: the engine, then the status (per optimisation when they differ)."""
    out = []
    for head, zh in (("native", "原生"), ("sb", "SB"), ("tb", "TB")):
        a, b = statuses[SERIES.index(head + "-dev")], statuses[SERIES.index(head + "-release")]
        out.append(zh + (" " + STATUS_RUN[a] if a == b else " dev " + STATUS_RUN[a] + "／release " + STATUS_RUN[b]))
    return "；".join(out)


def sites_zh(sites):
    """The positions of one arm, in the order of the series."""
    return "；".join(SERIES_ZH[s] + " " + p for s, p in sorted(sites.items(), key=lambda kv: SERIES.index(kv[0])) if p is not None) or "—"


def in_lanes(table, arm, pick):
    """What `pick` makes of one release in every lane that measured it: the lane, then the entry of the release."""
    out = []
    for lane, v in sorted(table.items(), key=lambda kv: LANES.index(kv[0])):
        if arm in v:
            out.append(LANE_ZH[lane] + " " + pick(v[arm]))
    return "；".join(out)


def attribution_rows(T):
    """One row per baseline question.  A-050 and A-108 keep the row of P5.122; the row of A-104 is this stage's measurement, with what
    P5.122 measured in the pinned lane carried from its row."""
    out = dict(T["p_attribution"])
    i, m, c = "A-104", MEASURED, T["c108"]["A-104"]
    prior = T["p_attribution"][i]

    def lane_first(table):
        """The P5.122 row is role -> arm; the lane structure is arm -> role."""
        return {arm: {role: table[role][arm] for role in ROLES} for arm in ARMS[:2]}

    ordinary = dict(m["ordinary"], pinned=dict(lane_first(prior["ordinary"]), **m["ordinary"]["pinned"]))
    sites = dict(SITES["ordinary"], pinned=dict(lane_first(prior["sites"]), **SITES["ordinary"]["pinned"]))
    out[i] = dict(
        a_id=i, package=c["package"], original_version=c["original_version"], reference_version=c["reference_version"], conclusion="inherent",
        arms=sorted(ARMS), clients=dict(ordinary=HELDOUT, public=NORMAL["public"], private=NORMAL["private"]), expected=EXPECTED, checked=CHECKED,
        ordinary=ordinary, sites=sites,
        target=dict(client=TARGET, slot=SLOT, statuses=m["target"], sites=SITES["target"]),
        model=dict(client=MODEL, file=MODEL_FILE[i], statuses=m["model"], sites=SITES["model"]),
        p595=prior["p595"], same_source=prior["same_source"], note=ATTRIBUTION_NOTE[i],
    )
    return out


def maintenance_rows(T):
    """One row per maintainer revision of a baseline question.  A-050 and A-108 keep the row of P5.122; A-104-r1 is this stage's measurement."""
    out = dict(T["p_maintenance"])
    i, m = "A-104", MEASURED
    j = next(s for s in T["specs"] if s["name"] == i + "-" + REVISED[i])["spec"]
    stdout = {}
    for r in T["runs"]:
        if r["kind"] == "target":
            stdout.setdefault(r["lane"], {})[r["arm"]] = r["stdout"]
    out[i] = dict(
        name=i + "-" + REVISED[i], a_id=i, revision=REVISED[i], patch=j["patch"], tree=j["after"], origin=j["origin"], files=sorted(j["files"]),
        original_version=j["base"], reference_version=j["consulted"], slots=[SLOT], target=m["target"], sites=SITES["target"],
        ordinary=m["ordinary"], model=m["model"], model_sites=SITES["model"],
        clients=dict(target=TARGET, ordinary=HELDOUT, model=MODEL, model_file=MODEL_FILE[i]),
        output=dict(newer=stdout["newer"]["reference"], original=stdout["newer"]["old"] == stdout["newer"]["reference"], revision=stdout["newer"]["r1"] == stdout["newer"]["reference"],
                    pinned=stdout["pinned"]["r1"]),
        receipts={kind: sum(1 for r in T["runs"] if r["a_id"] == i and r["arm"] == "r1" and r["kind"] == kind) for kind in KIND},
        note=MAINTENANCE_NOTE[i],
    )
    return out


def attribution_view(T, rows):
    """One row per baseline question.  The row of A-104 names the lane of every measurement; the other two are rendered as P5.122 did."""

    heads = ("编号", "包", "原版", "参考版", "结论", "留出客户端原版", "留出客户端参考版", "留出客户端维护修订", "公开回归原版", "公开回归参考版", "私有回归原版", "私有回归参考版",
             "留出客户端诊断位置原版", "留出客户端诊断位置参考版", "公开回归诊断位置原版", "公开回归诊断位置参考版", "补充程序原版", "补充程序参考版", "补充程序维护修订",
             "补充程序诊断位置原版", "补充程序诊断位置参考版", "补充程序诊断位置维护修订", "原目标原版", "原目标参考版", "原目标维护修订", "原目标诊断位置原版",
             "P5.95 记录的位置", "P5.95 换工具链的位置", "两个发行版相同的文件", "说明")

    def row(r):
        def model(arm, table, render):
            if "target" in r:
                return in_lanes(r["model"][table], arm, render)
            return render(r["model"][table][arm]) if r["model"] and arm in r["model"][table] else "—"

        if "target" in r:
            client = lambda role, arm: in_lanes(r["ordinary"], arm, lambda roles: series_zh(roles[role])) or "—"
            place = lambda role, arm: in_lanes(r["sites"], arm, lambda roles: sites_zh(roles[role])) or "—"
            target = lambda arm: in_lanes(r["target"]["statuses"], arm, STATUS_RUN.__getitem__)
            cells = dict(
                公开回归诊断位置原版=place("public", "old"), 公开回归诊断位置参考版=place("public", "reference"),
                原目标原版=target("old"), 原目标参考版=target("reference"), 原目标维护修订=target("r1"), 原目标诊断位置原版=in_lanes(r["target"]["sites"], "old", lambda p: p) or "—")
        else:
            client = lambda role, arm: series_zh(r["ordinary"][role][arm])
            place = lambda role, arm: sites_zh(r["sites"][role][arm])
            cells = dict(
                公开回归诊断位置原版=place("public", "old"), 公开回归诊断位置参考版=place("public", "reference"),
                原目标原版="—", 原目标参考版="—", 原目标维护修订="—", 原目标诊断位置原版="—")
        cells.update(
            留出客户端原版=client("ordinary", "old"), 留出客户端参考版=client("ordinary", "reference"), 留出客户端维护修订=client("ordinary", "r1"),
            公开回归原版=client("public", "old"), 公开回归参考版=client("public", "reference"), 私有回归原版=client("private", "old"), 私有回归参考版=client("private", "reference"),
            留出客户端诊断位置原版=place("ordinary", "old"), 留出客户端诊断位置参考版=place("ordinary", "reference"),
            补充程序原版=model("old", "statuses", series_zh), 补充程序参考版=model("reference", "statuses", series_zh), 补充程序维护修订=model("r1", "statuses", series_zh),
            补充程序诊断位置原版=model("old", "sites", sites_zh), 补充程序诊断位置参考版=model("reference", "sites", sites_zh), 补充程序诊断位置维护修订=model("r1", "sites", sites_zh),
            **{"P5.95 记录的位置": "；".join("%s %s" % (s, p) for s, p in sorted(r["p595"]["site"].items())),
               "P5.95 换工具链的位置": r["p595"]["newer"]["site"] if "newer" in r["p595"] else "—",
               "两个发行版相同的文件": "、".join(sorted(r["same_source"])) if r["same_source"] else "—"})
        check(set(cells) == set(heads[5:-1]), "诊断归因表的列 " + r["a_id"])
        return dict(编号=r["a_id"], 包=r["package"], 原版=r["original_version"], 参考版=r["reference_version"], 结论=CONCLUSION_123[r["conclusion"]], **cells, 说明=r["note"])

    return heads, [row(r) for r in rows]


def maintenance_view(T, rows):
    def old(r):
        return dict(
            **{"原目标：原版": "、".join(STATUS_RUN[s] for s in r["targets"]["old"]), "原目标：参考版": "、".join(STATUS_RUN[s] for s in r["targets"]["reference"]),
               "原目标：维护修订": "、".join(STATUS_RUN[s] for s in r["targets"]["r1"]),
               "原目标的诊断位置：原版": "；".join("%s %s" % (slot, p) for slot, p in zip(r["slots"], r["sites"]["old"]) if p is not None) or "—",
               "原目标输出与参考版相同": r["output"]["revision"], "留出客户端：原版": series_zh(r["ordinary"]["old"]), "留出客户端：参考版": series_zh(r["ordinary"]["reference"]),
               "留出客户端：维护修订": series_zh(r["ordinary"]["r1"]), "公开回归：维护修订": series_zh(r["normal"]["public"]), "私有回归：维护修订": series_zh(r["normal"]["private"]),
               "补充程序：原版": series_zh(r["model"]["old"]), "补充程序：参考版": series_zh(r["model"]["reference"]), "补充程序：维护修订": series_zh(r["model"]["r1"])})

    def lane(r):
        held = lambda arm: in_lanes(r["ordinary"], arm, lambda roles: series_zh(roles["ordinary"]))
        return dict(
            **{"原目标：原版": in_lanes(r["target"], "old", STATUS_RUN.__getitem__), "原目标：参考版": in_lanes(r["target"], "reference", STATUS_RUN.__getitem__),
               "原目标：维护修订": in_lanes(r["target"], "r1", STATUS_RUN.__getitem__),
               "原目标的诊断位置：原版": in_lanes(r["sites"], "old", lambda p: p) or "—",
               "原目标输出与参考版相同": r["output"]["revision"],
               "留出客户端：原版": held("old"), "留出客户端：参考版": held("reference"), "留出客户端：维护修订": held("r1"),
               "公开回归：维护修订": in_lanes(r["ordinary"], "r1", lambda roles: series_zh(roles["public"])),
               "私有回归：维护修订": in_lanes(r["ordinary"], "r1", lambda roles: series_zh(roles["private"])),
               "补充程序：原版": in_lanes(r["model"], "old", series_zh), "补充程序：参考版": in_lanes(r["model"], "reference", series_zh),
               "补充程序：维护修订": in_lanes(r["model"], "r1", series_zh)})

    heads = ("名称", "编号", "任务摘要", "修订", "补丁", "原版", "参考版", "来源方式", "文件", "原目标：原版", "原目标：参考版", "原目标：维护修订", "原目标的诊断位置：原版",
             "原目标输出与参考版相同", "留出客户端：原版", "留出客户端：参考版", "留出客户端：维护修订", "公开回归：维护修订", "私有回归：维护修订", "补充程序：原版", "补充程序：参考版",
             "补充程序：维护修订", "回执", "说明")
    out = []
    for r in rows:
        check(set((lane if "target" in r else old)(r)) == set(heads[9:22]), "维护修订表的列 " + r["name"])
        out.append(dict(名称=r["name"], 编号=r["a_id"], 任务摘要=T["c108"][r["a_id"]]["contract"], 修订=r["revision"], 补丁=r["patch"], 原版=r["original_version"],
                        参考版=r["reference_version"], 来源方式=ORIGIN_ZH[r["origin"]], 文件=r["files"], **(lane if "target" in r else old)(r), 回执=r["receipts"], 说明=r["note"]))
    return heads, out


def runs_view(T, rows):
    return ("编号", "类别", "环境", "端", "修订", "对象", "系列或配置", "客户端", "结果", "退出码", "解释器", "模式", "优化", "诊断位置", "回执"), [
        dict(编号=r["a_id"], 类别=KIND_ZH[r["kind"]], 环境=LANE_ZH[r["lane"]], 端=ARM_ZH[r["arm"]], 修订=r["revision"], 对象=ROLE_ZH.get(r["role"], r["role"]),
             系列或配置=r["series"] or r["slot"] or "—", 客户端=r["client"], 结果=STATUS_RUN[r["status"]], 退出码=r["code"], 解释器=r["engine"] or "—", 模式=r["mode"] or "—",
             优化=r["optimization"] or "—", 诊断位置=r["site"] or "—", 回执=r["receipt"]) for r in rows]


VIEWS = (("overview", overview_rows, overview_view), ("admitted", admitted_rows, admitted_view), ("backlog", backlog_rows, backlog_view), ("freeze", freeze_rows, freeze_view),
         ("calibration", calibration_rows, calibration_view), ("variants", variant_rows, variants_view), ("revisions", revision_rows, revisions_view), ("batches", batch_rows, batches_view))
STAGE_VIEWS = (("attribution", lambda T: list(T["attribution"].values()), attribution_view), ("maintenance", lambda T: list(T["maintenance"].values()), maintenance_view),
               ("runs", lambda T: T["runs"], runs_view))


def tables(T):
    """Every derived file of the stage, as bytes."""
    out = {}
    for name, rows_fn, view in VIEWS:
        rows = rows_fn(T)
        heads, zh = view(T, rows)
        out[name + ".jsonl"] = jsonl_bytes(rows)
        out[name + ".zh.csv"] = csv_bytes(heads, zh)
    for name, rows_fn, view in STAGE_VIEWS:
        rows = rows_fn(T)
        heads, zh = view(T, rows)
        out[name + ".zh.csv"] = csv_bytes(heads, zh)
    out["receipts.zh.csv"] = csv_bytes(*receipts_view(T))
    out["LIMITS.zh.md"] = limits_text(T, statistics(T)).encode("utf-8")
    out["summary.json"] = (json.dumps(statistics(T), ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")
    return out

# ---------------------------------------------------------------- checks
def site_of(e):
    """Where the first undefined-behaviour report or compiler error of a stream points to: a position inside the library
    without the temporary directory, 'standard_library' for the sources of the toolchain, or None when there is none.
    A path that is not absolute is relative to the root of a package that is the project itself; a dependency of the registry
    is named by its crate and version."""
    lines = e.decode("utf-8", "replace").splitlines()
    for n, line in enumerate(lines):
        if line.startswith(("error: Undefined Behavior", "error[E")):
            for follow in lines[n + 1:n + 8]:
                m = re.match(r"\s*--> (\S+?):(\d+):(\d+)$", follow)
                if m:
                    if "/subject/" in m.group(1):
                        return m.group(1).split("/subject/", 1)[1] + ":%s:%s" % (m.group(2), m.group(3))
                    if not m.group(1).startswith("/"):
                        return "%s:%s:%s" % m.groups()
                    dep = re.search(r"/registry/src/[^/]+/([-A-Za-z0-9_.]+)/src/(.+)$", m.group(1))
                    if dep:
                        return "%s/src/%s:%s:%s" % (dep.group(1), dep.group(2), m.group(2), m.group(3))
                    return "standard_library" if "/rustlib/src/rust/library/" in m.group(1) else "outside"
            return None
    return None


def canonical(b):
    """The output with the interpreter banner removed, as the harness compares it."""
    return b[113:] if len(b) > 113 and sha(b[:113]) == BANNER else b


def run_status(code, b, e):
    """The status of an original target under Miri, by the rule of the harness that ran it."""
    if code is None:
        return "timeout"
    if UB in e:
        return "diagnostic"
    if b"unsupported operation" in e or b"Please run on a simd compatible" in e:
        return "environment"
    if b"could not compile" in e or b"error[E" in e:
        return "build"
    if code == 0 and not re.search(rb"(?m)^error[:\[]", e):
        return "pass"
    if b"memory leaked" in e or b"memory leak" in e:
        return "leak"
    if b"panicked at" in e or code == 101:
        return "panic"
    return "review"


def client_status(code, b, e, expected):
    """The status of an ordinary or supplementary client, by the rule of the runner of this stage."""
    if code is None:
        return "timeout"
    if UB in e:
        return "diagnostic"
    if b"could not compile" in e or b"error[E" in e:
        return "build"
    if code == 0 and not re.search(rb"(?m)^(?:fatal )?error(?:\[E\d+\])?:", e):
        if expected is None:
            return "pass"
        return "match" if sha(canonical(b)) == expected else "output_changed"
    if code == 101 or b"panicked at" in e:
        return "panic"
    return "nonzero"


def fingerprint(x):
    """The digest of a resolved graph, as the harness computes it."""
    return sha(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())


def graph_of(raw):
    """Fingerprint of the resolved graph in the output of `cargo metadata --format-version 1`."""
    d = json.loads(raw)
    pkgs = {p["id"]: p for p in d["packages"]}
    nodes = {p["id"]: p for p in d["resolve"]["nodes"]}
    check(set(pkgs) == set(nodes), "依赖图不完整")
    return fingerprint(sorted((p["name"], p["version"], p.get("source") or "path", sorted(nodes[k]["features"])) for k, p in pkgs.items())), pkgs, nodes, d["resolve"]["root"]


def lock_packages(lock):
    """name, version and checksum of every registry package of a Cargo.lock, without a TOML parser."""
    out = {}
    for block in re.split(r"(?m)^\[\[package\]\]\s*$", lock.decode("utf-8"))[1:]:
        row = dict(re.findall(r'(?m)^(name|version|source|checksum) = "([^"]*)"$', block))
        if "source" in row:
            check(row["name"] not in out or out[row["name"]] != row["version"], "锁里的包重复")
            out[(row["name"], row["version"])] = row.get("checksum", "")
    return out
def run_key(r):
    """The fixed order of the receipts of this stage: kind, lane, arm, client, series."""
    return (r["a_id"], KIND.index(r["kind"]), LANES.index(r["lane"]), ARMS.index(r["arm"]), r["role"] != "target", r["role"], SERIES.index(r["series"]) if r["series"] else "",
            r["slot"] or "")


def measured(i, kind, lane, arm, role, series, slot):
    """What the stage measured for one receipt, from the published constants: client, status, interpreter and series."""
    if kind == "target":
        return dict(client=TARGET, status=MEASURED["target"][lane][arm], engine="miri", mode="default", optimization="dev", toolchain=TOOLCHAINS[lane]["environment"],
                    platform=STANDARD, build="pass", codes=[])
    head, opt = series.split("-")
    common = dict(engine=ENGINE[head], mode=head, optimization=opt, toolchain=TOOLCHAINS[lane]["environment"], platform=STANDARD)
    if kind == "ordinary":
        return dict(common, client=HELDOUT if role == "ordinary" else NORMAL[role], status=MEASURED["ordinary"][lane][arm][role][SERIES.index(series)])
    return dict(common, client=MODEL, status=MEASURED["model"][lane][arm][SERIES.index(series)])


def published_site(i, kind, lane, arm, role, series, slot):
    """Where the report of a receipt points to, as published."""
    if kind == "target":
        return SITES["target"][lane][arm]
    if kind == "ordinary":
        return SITES["ordinary"][lane][arm][role][series]
    return SITES["model"][lane][arm][series]


def expected_runs():
    """Every receipt the stage must have: the original target once per arm and lane, the three ordinary clients of each arm and lane that
    was measured, and the supplementary client of each arm and lane that was measured."""
    out = [("A-104", "target", lane, arm, "target", None, SLOT) for lane, arms in sorted(MEASURED["target"].items()) for arm in arms]
    out += [("A-104", "ordinary", lane, arm, role, s, None) for lane, arms in sorted(MEASURED["ordinary"].items()) for arm, roles in arms.items() for role, st in sorted(roles.items()) for s in SERIES]
    out += [("A-104", "supplementary", lane, arm, Path(MODEL_FILE["A-104"]).stem, s, None) for lane, arms in sorted(MEASURED["model"].items()) for arm in arms for s in SERIES]
    return sorted(out, key=lambda t: (t[0], KIND.index(t[1]), LANES.index(t[2]), ARMS.index(t[3]), t[4] != "target", t[4], SERIES.index(t[5]) if t[5] else "", t[6] or ""))


def reports(lane, role, arm):
    """The positions inside the library where the Miri series of one client on one release report, and the statuses of its native series."""
    m, sites = MEASURED["ordinary"][lane][arm][role], SITES["ordinary"][lane][arm][role]
    return sorted({sites[s] for s, k in zip(SERIES, m) if k == "diagnostic"}), m[:2]


def index_reason(r):
    return "补入回执索引：%s，%s 环境的 %s 端的 %s%s。" % (KIND_ZH[r["kind"]], LANE_ZH[r["lane"]], ARM_ZH[r["arm"]], ROLE_ZH.get(r["role"], r["role"]),
                                                  (" " + r["series"]) if r["series"] else (" " + r["slot"] if r["slot"] else ""))


def expected_changes(T):
    """The change list of the stage, recomputed from the receipt index and the published revision."""
    return [dict(kind="index_addition", a_id=r["a_id"], was="", now=r["receipt"], reason=index_reason(r)) for r in T["runs"]] + [
        dict(kind="review_flag", a_id=i, was="ordinary_review", now="ordinary_attributed_inherent", reason=CHANGED) for i in sorted(REVISED)] + [
        dict(kind="revision", a_id=i, was="", now=i + "-" + REVISED[i], reason=REVISION_REASON) for i in sorted(REVISED)] + [
        dict(kind="receipt_index", a_id="", was=str(len(T["p_receipts"])), now=str(len(T["receipts"])), reason=INDEX_REASON % (len(T["p_receipts"]), len(T["receipts"])))]
def check_stage(T, stage):
    """The tables of this stage against each other, against the published measurements and against the receipt index."""
    m, sites = MEASURED, SITES
    # Every client in every lane and arm that Miri could run: native and Tree Borrows agree, Stacked Borrows reports.  The held-out and the private
    # client report in ArchivedVec::as_slice, the public client in the check macro of the bytecheck dependency, at the same line of both of its releases.
    vec = ["src/vec.rs:56:18"] * 2
    running = ["match", "match", "diagnostic", "diagnostic", "match", "match"]
    check(set(m["ordinary"]) == set(m["model"]) == set(LANES) and set(m["target"]) == set(LANES) and set(m["ordinary"]["newer"]) == {"old", "reference"}
          and set(m["ordinary"]["pinned"]) == {"r1"} and set(m["model"]["newer"]) == {"old", "reference"} and set(m["model"]["pinned"]) == {"r1"}
          and set(m["target"]["newer"]) == set(ARMS) and set(m["target"]["pinned"]) == set(ARMS), "本阶段的端与环境")
    for lane, arms in (("newer", ARMS[:2]), ("pinned", ARMS[2:])):
        for arm in arms:
            for role in ("ordinary", "private"):
                check(m["ordinary"][lane][arm][role] == running and [sites["ordinary"][lane][arm][role][s] for s in SERIES] == [None, None] + vec + [None, None],
                      "独立普通检查的实测 %s %s %s" % (lane, arm, role))
            check(m["ordinary"][lane][arm]["public"] == running and [sites["ordinary"][lane][arm]["public"][s] for s in SERIES] == [None, None] + [PUBLIC_SITE[arm]] * 2 + [None, None],
                  "公开回归的实测 %s %s" % (lane, arm))
    # The P5.122 measurement in the pinned lane, carried with its row: neither release builds there.
    prior = T["p_attribution"]["A-104"]
    check(all(prior["ordinary"][role][arm] == ["match", "match"] + ["build"] * 4 and [prior["sites"][role][arm][s] for s in SERIES] == [None, None] + ["src/polyfill.rs:8:16"] * 4
              for role in ROLES for arm in ARMS[:2]) and prior["conclusion"] == "uninterpretable", "A-104 在锁定环境的实测应是 P5.122 的那一行")
    # The supplementary client: the revision and the reference release get as far as the round trips and report in the same place; the original release
    # fails on the assertion of the panic-in-drop scenario before it gets there.
    for lane, arm in (("pinned", "r1"), ("newer", "reference")):
        check(m["model"][lane][arm] == ["pass", "pass", "diagnostic", "diagnostic", "pass", "pass"] and [sites["model"][lane][arm][s] for s in SERIES] == [None, None] + vec + [None, None],
              "补充程序的实测 %s %s" % (lane, arm))
    check(m["model"]["newer"]["old"] == ["panic"] * 6 and not any(sites["model"]["newer"]["old"].values()), "补充程序在原版上应断言中止")
    # The original target: the original reports in the newer lane; the reference and the revision pass there; neither release builds in the pinned lane.
    check(m["target"]["newer"]["old"] == "diagnostic" and m["target"]["newer"]["reference"] == m["target"]["newer"]["r1"] == m["target"]["pinned"]["r1"] == "pass"
          and m["target"]["pinned"]["old"] == m["target"]["pinned"]["reference"] == "build" and sites["target"]["pinned"]["old"] == sites["target"]["pinned"]["reference"] == "src/polyfill.rs:8:16"
          and sites["target"]["newer"]["old"] == "standard_library" and [sites["target"][l]["reference"] for l in LANES] == ["src/polyfill.rs:8:16", None]
          and sites["target"]["newer"]["r1"] is None, "A-104 原目标的实测")
    # The P5.95 record of the newer nightly stopped at the same place, on the same dependency graph; the files it is in are the same in both releases.
    check(prior["p595"]["newer"]["site"] == "src/vec.rs:56:18" and SAME_FILE in SAME_SOURCE, "A-104 的 P5.95 记录")
    for i in PRIOR:
        row = T["p_attribution"][i]
        check(T["attribution"][i] == row and T["maintenance"][i] == T["p_maintenance"][i] and row["conclusion"] == "second_ub", "P5.122 的两行应原样保留 " + i)
    # The tables of the stage are the published measurement.
    check(T["attribution"] == attribution_rows(T), "诊断归因表应由实测常量重算")
    check(T["maintenance"] == maintenance_rows(T), "维护修订表应由实测常量与本阶段回执重算")
    out = T["maintenance"]["A-104"]
    check(out["output"]["revision"] and digest(stage / "supplementary" / MODEL_FILE["A-104"]) == MODEL, "维护修订的输出或补充程序 A-104")
    rows = T["runs"]
    check([run_key(r) for r in rows] == sorted(run_key(r) for r in rows) and len({r["receipt"] for r in rows}) == len(rows), "本阶段回执的顺序或唯一性")
    check([(r["a_id"], r["kind"], r["lane"], r["arm"], r["role"], r["series"], r["slot"]) for r in rows] == expected_runs(), "本阶段回执应覆盖每个环境、每个端、每个客户端、每个系列各一次")
    for r in rows:
        i, kind, lane, arm, role, series, slot = (r[k] for k in ("a_id", "kind", "lane", "arm", "role", "series", "slot"))
        want = measured(i, kind, lane, arm, role, series, slot)
        site = published_site(i, kind, lane, arm, role, series, slot)
        check(T["receipts"].get(r["receipt"]) == dict(a_id=i, kind=kind, receipt=r["receipt"], revision=ARM_OF[arm], roles=[role + "_" + lane + "_" + arm]), "回执索引与本阶段回执不一致 " + r["receipt"][:12])
        check(all(r[k] == v for k, v in want.items()) and r["revision"] == ARM_OF[arm] and r["code"] == CODE[want["status"]] and r["site"] == site
              and (site is None) == (want["status"] not in ("diagnostic", "build")) and all(DIGEST.fullmatch(r[k]) for k in ("stdout", "stderr", "client", "receipt")),
              "本阶段回执与实测不一致 " + r["receipt"][:12])
    return dict({kind: sum(1 for r in rows if r["kind"] == kind) for kind in KIND})
def label(name):
    stem = name.split(".")[0]
    return {"LIMITS": "已知限制", "summary": "统计"}.get(stem) or LABEL[stem] + ("" if name.endswith(".jsonl") else "中文表")
def check_tables(T, stage):
    for name in IDENTICAL:
        check((stage / name).read_bytes() == (stage.parent / PREV / name).read_bytes(), name + " 必须与 " + PREV + " 逐字节相同")
    # Receipt index: the previous one plus exactly the receipts of this stage, every one of them listed in the runs table.
    additions = set(T["receipts"]) - set(T["p_receipts"])
    check(set(T["p_receipts"]) <= set(T["receipts"]) and all(T["receipts"][h] == T["p_receipts"][h] for h in T["p_receipts"]), "回执索引相对 " + PREV + " 发生变化")
    check({r["receipt"] for r in T["runs"]} == additions and all(T["receipts"][h]["a_id"] in REVISED for h in additions), "回执索引新增应恰为本阶段的回执")
    report = check_stage(T, stage)
    check(T["changes"] == expected_changes(T), "变更清单与本阶段表不一致")
    check(len(T["changes_csv"]) == len(T["changes"]) and all(r["编号"] == x["a_id"] and r["类型"] == x["kind"] and r["原值"] == x["was"] and r["现值"] == x["now"] and r["说明"] == x["reason"]
                                                           for r, x in zip(T["changes_csv"], T["changes"])), "变更清单中文表不一致")
    for name, data in tables(T).items():
        check((stage / name).read_bytes() == data, "%s %s 与冻结输入重算不一致" % (label(name), name))
    return dict(receipts=len(T["receipts"]), added=len(additions), **report)
def check_controlled(root, T, stage, ex):
    """Read every indexed receipt back from the controlled root and tie it to its index entry; read the receipts of this stage in
    detail (location, identity, toolchain record, recorded project, registry inputs, logs parsed again with the rule of the runner,
    statuses and positions), then the P5.95 records and the two rkyv releases; finally rerun the controlled check of P5.122.
    `ex` is evaluation/execution."""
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

    def keep(p, logs):
        """Every output file a receipt names must be there, a regular file, with the recorded digest."""
        for label, z in logs.items():
            check(re.fullmatch(r"[A-Za-z0-9_-]+", label), "不可信的输出文件名")
            for ext in ("stdout", "stderr"):
                log = p.with_name(label + "." + ext)
                check(not log.is_symlink() and log.is_file() and digest(log) == z[ext], "输出摘要不符 " + p.parent.name)
                streams.add(log)

    def load(h, a_id):
        check(h in found, "缺少受控回执 %s（%s）" % (h[:12], a_id))
        if h not in loaded:
            p = found[h]
            r = read(p)
            check(r.get("a_id", r.get("data", {}).get("a_id")) == a_id, "回执编号错误 " + h[:12])
            keep(p, r["logs"] if "logs" in r else {"meta": r["metadata"], "observed": r["result"]} if "metadata" in r else {"observed": r["result"]})
            loaded[h] = (r, p)
        return loaded[h]

    rev = {(s["spec"]["a_id"], s["spec"]["patch"]): s["name"].rsplit("-", 1)[1] for s in T["specs"]}
    own = {r["receipt"] for r in T["runs"]}
    for h, z in T["receipts"].items():
        if h in own:
            continue  # the receipts of this stage are read in detail below
        r, p = load(h, z["a_id"])
        kind, revision, patch = shape(r)
        if revision is None:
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
    for r in T["runs"]:
        counts.setdefault(r["a_id"], Counter())[r["kind"]] += 1
    check({i: dict(c) for i, c in counts.items()} == {i: dict(c) for i, c in T["receipt_counts"].items() if c}, "回执汇总与受控回执不一致")
    # The toolchains of the two lanes, as recorded under control.
    lanes = read(folder / "a110-admission" / STAGE / "lanes.json")
    check(lanes == TOOLCHAINS and set(lanes) == set(LANES) and lanes["pinned"]["environment"] != lanes["newer"]["environment"], "两条工具链的记录")
    # The registry inputs of the recorded target locks: every package checked against the checksum in the lock, read from the object store.
    adm = folder / "a110-admission" / STAGE
    locks = {}
    for side, project in TARGET_PROJECT.items():
        lock = (folder / "objects" / project["lock"][:2] / project["lock"]).read_bytes()
        check(sha(lock) == project["lock"], "原目标登记工程的锁 " + side)
        packages = locks[side] = lock_packages(lock)
        rec = read(adm / "inputs" / project["lock"][:16] / "record.json")
        store = adm / "inputs" / project["lock"][:16]
        check(rec["arm"] == ("old" if side == "original" else "reference") and rec["lock"] == project["lock"] and rec["absent"] == [] and sorted((x["name"], x["version"]) for x in rec["packages"]) == sorted(packages), "注册表输入的清单 " + side)
        for x in rec["packages"]:
            crate = store / "cache" / rec["index"] / ("%s-%s.crate" % (x["name"], x["version"]))
            check(packages[(x["name"], x["version"])] == x["checksum"] and digest(crate) == x["crate"] and x["origin"] in ("harness", "fetched"), "注册表输入的包 " + x["name"])
            check(x["index"] is None or digest(store / "index" / rec["index"] / ".cache" / prefix(x["name"]).lower() / x["name"].lower()) == x["index"], "注册表输入的索引项 " + x["name"])
    # The receipts of this stage in detail: where each one is, which toolchain, release and client it ran, and what its logs say.
    links = {(x["a_id"], x["binding"]): x for x in T["links"].values()}
    specs = {(s["spec"]["a_id"], s["name"].rsplit("-", 1)[1]): s["spec"] for s in T["specs"]}
    f = T["formal"]["A-104"]
    for row in T["runs"]:
        h, lane, arm, kind = row["receipt"], row["lane"], row["arm"], row["kind"]
        check(h in found, "缺少受控回执 " + h[:12])
        p = found[h]
        r = read(p)
        x = r["source"]
        side = "reference" if arm == "reference" else "original"
        check(p.relative_to(folder).parts[:6] == ("a110-admission", STAGE, GROUP[kind], lane, "A-104", arm) and p.name == "result.json" and r["kind"] == kind and r["arm"] == arm
              and r["lane"] == lane and r["a_id"] == "A-104" and x["archive"] == f[side + "_archive"] and x["tree"] == f[side + "_tree"] and r["client"] == row["client"]
              and r["toolchain"] == TOOLCHAINS[lane]["environment"] and r["platform"] == STANDARD, "回执位置或身份 " + h[:12])
        if arm == "r1":
            # The maintainer tree starts from the original release and carries the published patch.
            spec = specs[("A-104", "r1")]
            check(x["patch"] == spec["patch"] and x["compiled"] == spec["after"] and x.get("revision") == "r1", "维护修订的源码树或补丁 " + h[:12])
        else:
            check(x["patch"] is None and x["compiled"] == x["tree"] and "revision" not in x, "发行版的源码树 " + h[:12])
        loaded[h] = (r, p)
        keep(p, {"observed": r["result"]})
        b, e = (p.parent / "observed.stdout").read_bytes(), (p.parent / "observed.stderr").read_bytes()
        if kind == "target":
            # The recorded project of the target: the release tree under the recorded manifest, lock and tests.
            project = TARGET_PROJECT[side]
            check(x["manifest"] == project["manifest"] and x["lock"] == project["lock"] and x["own_manifest"] == project["own_manifest"] and x["project"] == project["name"]
                  and x["adjustments"] == ["recorded_project"] and x["overlays"] == project["overlays"] and r["build"] == dict(status="pass", codes=[])
                  and set(r["logs"]) == {"meta", "check"} and r["logs"]["check"]["code"] == r["logs"]["meta"]["code"] == 0, "原目标的登记工程 " + h[:12])
            keep(p, r["logs"])
            errors = [m for line in (p.parent / "check.stdout").read_bytes().decode("utf-8", "replace").splitlines() if line.startswith("{")
                      for m in [json.loads(line)] if m.get("reason") == "compiler-message" and m["message"]["level"] == "error"]
            check(not errors, "原目标的构建日志 " + h[:12])
            link = links.get(("A-104", r["binding"]))
            check(link is not None and r["slot"] == link["slot"] == row["slot"] == SLOT and r["profile"] == link["profile"] == "miri" and r["selector"] == ["--test", TEST]
                  and link["selector"] == SELECTOR and r["client"] == link["client"] == TARGET and r["contract"] == link["contract"] == f["contract"], "原目标的配置 " + h[:12])
            g, pkgs, nodes, top = graph_of((p.parent / "meta.stdout").read_bytes())
            graph = {(p_["name"], p_["version"]) for p_ in pkgs.values() if p_.get("source")}
            check(g == x["graph"] and pkgs[top]["name"] == "rkyv" and pkgs[top]["version"] == VERSION[side] and not pkgs[top]["source"]
                  and graph <= set(locks[side]) and sorted(map(tuple, x["registry"])) == sorted(locks[side]), "原目标的依赖图 " + h[:12])
            status = run_status(r["result"]["code"], b, e)
        else:
            head, opt = r["series"].split("-")
            check(r["role"] == row["role"] and r["series"] == row["series"] and set(x["files"]) == {"src/bin/" + r["role"] + ".rs"} and r["result"]["engine"] == ENGINE[head]
                  and r["result"]["mode"] == head and r["result"]["optimization"] == opt, "普通检查的系列 " + h[:12])
            if kind == "ordinary":
                held = r["role"] == "ordinary"
                check(r["client"] == (HELDOUT if held else NORMAL[r["role"]]) and r["expected"] == (EXPECTED if held else CHECKED), "普通检查的客户端或预期输出 " + h[:12])
            else:
                check(r["client"] == MODEL and r["expected"] is None, "补充程序的客户端 " + h[:12])
            keep(p, {"meta": r["metadata"]})
            g, pkgs, nodes, top = graph_of((p.parent / "meta.stdout").read_bytes())
            subject, = [pkgs[k] for k in nodes[top]["dependencies"]]
            check(g == x["graph"] and pkgs[top]["name"] == "legal-pair" and subject["name"] == "rkyv" and subject["version"] == VERSION[side] and not subject["source"]
                  and x["lock"] == LOCK[side] and (side == "original" or g == P595_NEWER["graph"]), "普通检查的依赖图 " + h[:12])
            status = client_status(r["result"]["code"], b, e, r["expected"])
        check(r["result"] == dict(r["result"], status=status, stdout=sha(b), stderr=sha(e)) and all(row[k] == r["result"][k] for k in ("status", "code", "stdout", "stderr", "engine", "mode", "optimization"))
              and row["site"] == site_of(e), "本阶段回执与受控回执不一致 " + h[:12])
    # The P5.95 records of the held-out client on the reference releases, which stopped at the first report, and the newer nightly tried on A-104.
    for i in QUESTIONS:
        z = T["attribution"][i]["p595"]
        p = folder / z["record"]
        rec = read(p)
        check(rec["a_id"] == i and rec["arm"] == "reference" and rec["kind"] == "independent_positive_only" and rec["archive"] == T["formal"][i]["reference_archive"]
              and rec["source_tree"] == T["formal"][i]["reference_tree"] and rec["client"] == T["attribution"][i]["clients"]["ordinary"]
              and rec["expected"] == T["attribution"][i]["expected"] and rec["environment"] == z["environment"] and rec["status"] == z["status"]
              and set(rec["logs"]) == set(z["stderr"]) | {"metadata"}, "P5.95 的记录 " + i)
        for series in z["stderr"]:
            e = p.with_name(series + ".stderr").read_bytes()
            check(sha(e) == rec["logs"][series]["stderr"] == z["stderr"][series] and site_of(e) == z["site"][series]
                  and digest(p.with_name(series + ".stdout")) == rec["logs"][series]["stdout"], "P5.95 记录的诊断位置 " + i)
    z = T["attribution"]["A-104"]["p595"]["newer"]
    p, rec = folder / z["record"], read(folder / z["record"])
    check(rec["a_id"] == "A-104" and rec["arm"] == "reference" and rec["archive"] == f["reference_archive"] and rec["source_tree"] == f["reference_tree"]
          and rec["client"] == HELDOUT and rec["expected"] == EXPECTED and rec["environment"] == z["environment"] and rec["base_env"] == STANDARD and rec["status"] == z["status"]
          and rec["tool_files"] == TOOLCHAINS["newer"]["binaries"] and rec["sysroot"] == TOOLCHAINS["newer"]["previous"]["sysroot"] != TOOLCHAINS["newer"]["sysroot"]
          and rec["lock"] == P595_NEWER["lock"] and rec["graph"] == P595_NEWER["graph"], "P5.95 换 nightly 的记录")
    e = p.with_name("dev.stderr").read_bytes()
    check(sha(e) == rec["logs"]["dev"]["stderr"] == z["stderr"] and site_of(e) == z["site"] == "src/vec.rs:56:18" and UB in e and b"Stacked Borrows" in e, "P5.95 换 nightly 的诊断")
    # The rkyv files the A-104 report is in are the same in both releases, read from the two archives of the controlled case.
    members = json.loads((folder / "cases/A-104/index.json").read_bytes())["members"]
    for side in ("original", "reference"):
        h = f[side + "_archive"]
        check(any(m["sha256"] == h and "source_archive" in m["roles"] for m in members), "A-104 的发行版登记 " + side)
        obj = folder / "objects" / h[:2] / h
        check(obj.is_file() and not obj.is_symlink() and digest(obj) == h, "A-104 的发行版对象 " + side)
        with tarfile.open(fileobj=obj.open("rb"), mode="r:*") as t:
            for name, want in SAME_SOURCE.items():
                hit = [n for n in t.getnames() if n.endswith("/" + name)]
                check(len(hit) == 1 and sha(t.extractfile(hit[0]).read()) == want, "A-104 两个发行版应相同的文件 " + name)
    # The earlier receipts and the registries of P5.117 to P5.122, through the controlled check of P5.122.
    out = subprocess.run([sys.executable, "-I", "-B", str(ex / "regression_review" / PREV / "verify.py"), "--controlled", str(folder)], capture_output=True, text=True)
    check(out.returncode == 0, "%s 的受控核对未通过：%s" % (PREV, (out.stdout + out.stderr).strip()[-300:]))
    return dict(receipts=len(loaded), streams=len(streams))


def prefix(name):
    """The directory of a crate in the cache of the crates.io index."""
    return str(len(name)) if len(name) < 3 else "3/" + name[0] if len(name) == 3 else name[:2] + "/" + name[2:4]


def shape(r):
    """Kind, revision and maintainer patch of a receipt, from its own structure.  Receipts of P5.122 and of this stage name their arm."""
    if r.get("arm") in ARM_OF and r.get("kind") in ("build", "run", "ordinary", "supplementary") + KIND and "source" in r and "a_id" in r and "lane" in r:
        return r["kind"], ARM_OF[r["arm"]], r["source"].get("patch")
    if r.get("arm") in ARM_OF and r.get("kind") in ("build", "run", "ordinary", "supplementary") and "source" in r and "a_id" in r and "lane" not in r and r.get("kind") != "special":
        return r["kind"], ARM_OF[r["arm"]], r["source"].get("patch")
    if "role" in r and "miri" in r:
        return "special_run", None, None
    if "binding" in r and "result" in r:
        return "original" if r["source"].get("patch") is None else "run", None, r["source"].get("patch")
    if "side" in r and "codes" in r:
        return "build", None, r["source"].get("patch")
    if "status" in r and "codes" in r:
        return "build", None, r["source"].get("patch")
    if "client" in r and "stage" in r:
        return "supplementary", None, r["source"].get("patch")
    if "client" in r and "ordinary" in r and r.get("series") in HOLDOUT_SERIES:
        return "holdout", None, r["patch"]
    if "arm" in r and r.get("kind") == "independent_positive_only":
        return "positive", None, None
    if "data" in r and "side" in r.get("data", {}):
        return "registered", None, None
    if "patch" in r and "source_tree" in r:
        return "ordinary", None, r["patch"]
    raise ValueError("未知回执结构 " + str(r.get("a_id")))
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

    def first(p, pred, fn, key="a_id"):
        """Rewrite the first record of a table that satisfies `pred`."""
        rows = keyed(read(p), key)
        fn(rows[next(k for k, x in rows.items() if pred(x))])
        write_jsonl(p, rows.values())

    cases = [
        ("总表改写", lambda d: edit_jsonl(d / "overview.jsonl", lambda rows: rows["A-104"].__setitem__("flags", [])), "总表 overview.jsonl"),
        ("待办表改写", lambda d: edit_jsonl(d / "backlog.jsonl", lambda rows: rows["A-072"].__setitem__("missing", rows["A-072"]["missing"] + "（改写）")), "待办表 backlog.jsonl"),
        ("已准入表改写", lambda d: edit_jsonl(d / "admitted.jsonl", lambda rows: rows["A-104"]["maintenance"].__setitem__("targets", "0/1")), "已准入表 admitted.jsonl"),
        ("建议冻结集改写", lambda d: edit_jsonl(d / "freeze.jsonl", lambda rows: rows["A-104"].__setitem__("flags", ["ordinary_review"])), "冻结集 freeze.jsonl"),
        ("修订索引改写", lambda d: edit_jsonl(d / "revisions.jsonl", lambda rows: [x for x in rows.values() if x["name"] == "A-104-r1"][0].__setitem__("status", "selected"), "name"),
         "修订索引 revisions.jsonl"),
        ("归因表改写", lambda d: edit_jsonl(d / "attribution.jsonl", lambda rows: rows["A-104"].__setitem__("conclusion", "second_ub")), "诊断归因表应由实测常量重算"),
        ("P5.122 的归因行改写", lambda d: edit_jsonl(d / "attribution.jsonl", lambda rows: rows["A-050"].__setitem__("conclusion", "inherent")), "P5.122 的两行应原样保留"),
        ("维护修订表改写", lambda d: edit_jsonl(d / "maintenance.jsonl", lambda rows: rows["A-104"]["output"].__setitem__("revision", False)), "维护修订表应由实测常量与本阶段回执重算"),
        ("本阶段回执改状态", lambda d: first(d / "runs.jsonl", lambda x: x["status"] == "diagnostic", lambda x: x.__setitem__("status", "match"), "receipt"), "本阶段回执与实测不一致"),
        ("本阶段回执改位置", lambda d: first(d / "runs.jsonl", lambda x: x["site"], lambda x: x.__setitem__("site", "src/elsewhere.rs:1:1"), "receipt"), "本阶段回执与实测不一致"),
        ("回执索引漏录", lambda d: write_jsonl(d / "receipts.jsonl", [x for x in read(d / "receipts.jsonl") if x["a_id"] != "A-104"]), "回执索引"),
        ("回执索引改类别", lambda d: first(d / "receipts.jsonl", lambda x: x["a_id"] == "A-104" and x["kind"] == "target", lambda x: x.__setitem__("kind", "ordinary"), "receipt"),
         "回执索引与本阶段回执不一致"),
        ("变更清单改写", lambda d: edit_rows(d / "changes.jsonl", lambda rows: rows[-1].__setitem__("reason", "改写")), "变更清单"),
        ("统计改写", lambda d: edit_json(d / "summary.json", lambda s: s["delivery"]["attribution"].__setitem__("maintenance", [])), "统计 summary.json"),
        ("已知限制改写", lambda d: text(d / "LIMITS.zh.md", "P5.123 补量 A-104", "P5.123 没有补量 A-104"), "已知限制 LIMITS.zh.md"),
        ("正式记录改动", lambda d: edit_jsonl(d / "formal.jsonl", lambda rows: rows["A-001"].__setitem__("review_note", rows["A-001"]["review_note"] + "（改写）")), "逐字节相同"),
        ("补充程序改动", lambda d: (d / "supplementary/rkyv_model.rs").open("ab").write(b"// changed\n"), "补充程序 A-104"),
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
    p.add_argument("--self-test", action="store_true", help="在隔离副本上模拟十八类错误并要求全部被拒绝")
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
    s = "正式 %d 题、待办 %d 题、建议冻结 %d 题，冻结输入表与 %s 逐字节相同；三道基线题独立普通检查的诊断都已归因：A-050、A-108 的维护修订通过原目标与独立普通检查；A-104 换 nightly 补量，两个发行版在同一位置同样有 Stacked Borrows 诊断，是库里相对指针的设计，维护修订 r1 在两个环境通过原目标但消不掉这个诊断；17 道候选累计校准入轨 %d 道；回执索引 %d 份（新增 %d 份：原目标 %d、普通回归 %d、补充程序 %d）。" % (
        d["overview"]["admitted"], d["overview"]["pending"], d["overview"]["freeze"], PREV, d["calibration"]["verdicts"].get("calibrated", 0), r["receipts"], r["added"],
        r["target"], r["ordinary"], r["supplementary"])
    if "controlled" in r:
        s += "已读取 %d 份受控回执并核对 %d 份输出文件，其中本阶段 %d 份逐一重算位置、身份、工具链、登记工程、依赖图、状态与诊断位置，两条工具链的记录、注册表输入、P5.95 的四份记录与 rkyv 两个发行版读回一致，%s 的受控核对重跑通过。未重新运行原题，未运行模型。" % (
            r["controlled"]["receipts"], r["controlled"]["streams"], r["added"], PREV)
    else:
        s += "仅公开索引比对，未读取受控回执。"
    print("核对通过。" + s)
    return 0

if __name__ == "__main__":
    sys.exit(main())
