# P5.111 · 最终总表与接口契约冲突证据

2026-12-17 · 维护办理的收口版本。**正式评测集 90 题，接口契约冲突 20 题，合计 110 题。** 未达到 110/110：余下 20 题的原测试体本身包含不健全的 API 用法，任何健全修复都只能使其无法编译或中止，按准入标准不能计为通过。本版没有降低标准，也没有把编译拒绝或中止记为通过。

[正式 90 题](formal.jsonl) · [冲突 20 题](pending.jsonl) · [逐题冲突记录](conflicts.jsonl) · [冲突说明（中文）](conflicts.zh.json) · [110 题总表](ledger.zh.csv) · [315 项配置索引](requirements.csv) · [补丁索引](candidates.jsonl) · [回执索引](receipts.jsonl) · [统计清单](summary.json) · [校验器](verify.py)

## 最终统计

| 范围 | 题数 | 隔离组 | 目标 | 配置 | 来源 |
|---|---:|---:|---:|---:|---|
| P5.95 冻结基线 | 76 | 71 | 112 | 223 | 历史双端记录 |
| P5.109 复核准入 | 9 | 8 | 14 | 23 | P5.105–P5.107 受控回执 |
| P5.110 修复后准入 | 5 | 5 | 6 | 10 | 本机受控环境新回执 |
| **正式评测集** | **90** | **84** | **132** | **256** | 互斥并集 |
| 接口契约冲突 | 20 | 20 | 34 | 59 | 本版逐题记录 |
| **合计** | **110** | **102** | **166** | **315** | 与原 110 题完全一致 |

正式集与冲突集互斥，并集等于原 110 题。73 题沿用历史准入及复核标志（A-050、A-104、A-108 保留独立普通检查需复核的标记）。4 道编译差分题与 6 道缺入口题不在其内。

## 20 道冲突题

每题的测试用法、无法通过的原因、健全修复、证据回执与处理建议见 [conflicts.jsonl](conflicts.jsonl)。证据全部引用已核验的受控回执：原版 UB 诊断、健全修复下的编译拒绝或中止，以及同一修复的普通功能回归。

| 类别 | 题数 | 编号 |
|---|---:|---|
| Send/Sync 自动特征泄漏 | 8 | A-073 abox、A-074 atom、A-076 conqueue、A-079 hashconsing、A-080 late-static、A-081 lock_api、A-083 reffers、A-086 ticketed_lock |
| 悬垂引用 | 3 | A-059 dashmap、A-063 lru、A-068 ref-swap |
| 生命周期逃逸 | 2 | A-061 futures-task、A-070 self_cell |
| 别名可变引用 | 1 | A-060 error-stack |
| 守卫被消费后引用存活 | 1 | A-072 zerocopy |
| 读取未初始化填充字节 | 1 | A-020 rgb |
| 安全函数内解引用裸指针 | 1 | A-057 av-data |
| 越界下标需产出值 | 1 | A-046 simple-slab（2/4 通过） |
| 无约束泛型在展开后无有效值 | 1 | A-093 containers |
| UB 位于 proc-macro 依赖 | 1 | A-022 simd-json-derive |

其中 17 道的测试文件自带说明：两端使用同一程序，旧版触发 UB，修复版在编译期拒绝。8 道 Send/Sync 题的用户代码在两个线程上直接操作同一个 `Rc` 或 `Cell`，库无法在运行期保护。A-093 的归档适配层不允许修改。A-022 的 UB 由依赖 crate `simd-json-derive-int` 的代码生成产生，不在补丁范围内。

### 处理建议（需维护者决定）

- **改按编译差分计分。** 17 道题的健全修复已封存，普通功能回归均通过，静态拒绝证据完整，符合现有 4 道编译差分题的形态。
- **A-046** 的两个目标可拆分：`remove_offbyone` 已有健全修复并通过；`oob_index` 要求越界下标产出一个值，只能凭空提供默认值。
- **A-057** 可接受 `unsafe fn` 的静态拒绝，或另行设计只接收切片的安全 API。
- **A-093** 需要允许修改归档适配层，或接受展开时中止。
- **A-022** 需要把编辑范围扩大到 `simd-json-derive-int`，或更换依赖锁定。

## 交付物

| 交付物 | 位置 |
|---|---|
| 110 题正式评测总表 | [ledger.zh.csv](ledger.zh.csv)、[requirements.csv](requirements.csv) |
| 已准入 90 题 | [formal.jsonl](formal.jsonl)，逐题含修订、补丁摘要、配置结果与回执 |
| 待办 20 题 | [pending.jsonl](pending.jsonl)、[conflicts.jsonl](conflicts.jsonl) |
| 参考修复 | [P5.108/maintainer](../P5.108/maintainer)（38 份）、[P5.110/maintainer](../P5.110/maintainer)（5 份） |
| 逐题验证结果 | P5.109、P5.110 的准入记录与 315 项配置索引 |
| 证据索引 | [receipts.jsonl](receipts.jsonl)：回执摘要、编号与类别 |
| 可复核统计 | [summary.json](summary.json) |

## 如何核对

```sh
python3 -I -B evaluation/execution/regression_review/P5.111/verify.py
python3 -I -B evaluation/execution/regression_review/P5.111/verify.py --controlled ../Miragent-A120-private
```

带 `--controlled` 时另核对全部回执与输出文件摘要，并逐项复核冲突证据中声明的结论与回执一致。P5.95、P5.101、P5.104–P5.110 的冻结记录保持不变。新增回执位于受控根目录 `a110-admission/`。
