# Miragent Real-world · P5.111 独立复核

2026-12-17 · [审查提交 e6dcc67](https://github.com/jiuxiyan/Miragent-Dataset/commit/e6dcc6708039c6c19682ec666bfec9977ba80a29) · [原始交付说明](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.111/README.md)

**原题通过记录支持 90/110。建议在确定最终参考答案前重审 A-029、A-033、A-036。** 保留 90 题快照，给这 3 题加复核标记。若今天就要冻结一版，按这次新增改动的复核意见暂取 87 题。这个建议沿用既有 76 题的历史结论，包括 A-050、A-104、A-108 的独立回归复核标记。没有更改仓库的正式数量。

[全量复核表](review-110.csv) · [23 题工作表](worklist-23.zh.csv) · [7 项构建引用纠正表](fix-links-7.csv) · [下一位维护者提示词](NEXT.md)

## 1. 核实了哪些结果

| 范围 | 题数 | 独立组数 | 目标 | 配置 | 本次核实方式 |
|---|---:|---:|---:|---:|---|
| P5.95 旧版正式集 | 76 | 71 | 112 | 223 | 逐条比对原快照及原包，未复跑历史故障 |
| P5.109 新增 | 9 | 9 | 14 | 23 | 校对 P5.105–107 的底层回执、配置与源码摘要 |
| P5.110 新增 | 5 | 5 | 6 | 10 | 校对新回执、补丁和输入，另复跑普通功能 |
| P5.111 正式集 | 90 | 84 | 132 | 256 | 223 项历史记录加 33 项新增候选成功记录 |
| P5.111 待办 | 20 | 20 | 34 | 59 | 52 项编译拒绝、3 项中止、2 项 UB 诊断、2 项正常完成 |
| 总计 | 110 | 102 | 166 | 315 | 正式、待办按原编号互斥且全覆盖 |

组数不相加。P5.109 的 9 题涉及 9 组，和原基线重合 1 组，净增 8 组。正式集与待办共享 A-061 和 A-063 两个组。训练和评测切分必须保留组边界。官方说明中“73 题沿用历史准入”应改成“76 题沿用历史准入，其中 73 题原独立回归通过”。

- 在独立检出的提交上核对 P5.108–P5.111 四个校验器。P5.111 索引对应本机 245 份回执和 1,438 份输出。另从原始任务清单重新按编号、绑定、输入、选择器、配置、补丁和源码树核算。[统计与差异](counts.json)
- 43 份归档补丁在各自干净的原包上应用后均与记录的完整源码树一致。对七题的 17 条后续修订记录，已确认相对首轮的输入、清单、依赖锁和解析图等未改变。运行端的补丁及修复后源码身份与所选候选一致。[补丁复建表](patches-43.csv)
- 对 P5.110 的 5 题，独立复跑冻结普通检查 20 项，另做 20 项正常功能检查。每题覆盖原生和 Miri 各自的 dev 与 release 配置，40 项均通过。Miri 的 release 表示 Cargo 构建配置，不等同于原生优化执行。[逐项摘要](normal-40.csv)
- 这次没有重新执行历史故障或运行 Miragent。40 项检查不计入原目标的 315 项，也不能换算为模型修复率。原版 UB 依据沿用冻结记录与 P5.106 补件。未从头独立重新证明 76 份历史修复在所有合法输入下都正确。

## 2. 五份修订的判断

| 题目 | 建议 | 核实内容和限制 |
|---|---|---|
| A-019 r2 | 接受已登记目标 | 原题两项通过。补测有效排列、逆映射和重排结果均匹配。未填位置用最大无符号整数表示，是新增的缺位约定。不能把该标记当作有效索引。 |
| A-029 r1 | 暂缓参考实现定稿 | 两项原题及合法文本常量读取通过。说明声称“完整遍历”。代码只获取一次带边界的根读取器，随即返回另一条未检查读取路径的结果。泛型读取根对象不等于递归验证所有后续读取。当前证据不足以支持该保证。应改为让有界读取覆盖整个使用期，或提供等价的完整性依据。 |
| A-033 r2 | 接受 Option，整份补丁待改 | 读守卫、正常更新和缺失查询均通过。补丁同时改变了缓存返回值所有权及迭代接口。可选线程调度分支把缺失与 `Some(1000)` 比较，缺失反而满足“小于阈值”，后续又要求槽位存在。应显式要求槽位存在且计数合格，否则走既有回退路径。现有元数据仅启用默认特性和 `std_lock`，无法证明该分支正确。 |
| A-036 r1 | 暂缓，拒绝可写共用哨兵作为最终方案 | 四项原题以及正常插入、读取、可变访问和清空通过。任意越界下标都会得到同一个内部 NIL 节点的可变引用。错误访问可以改写内部状态，调用方也不能区分缺失与有效节点。建议缺失显式返回，或限定只读哨兵并给可变查询单独定义失败语义。避免虚构占位数据。 |
| A-052 r1 | 接受带明确语义标注的 Result | 原题日志包含未使用返回值的编译警告。另测合法转置、尺寸不匹配返回精确错误且输出不变，全部通过。仅指非原地接口。需注明从 panic 改为返回错误的兼容性变化，不宣称所有旧调用者都已处理错误，也不把本次补测描述为单独覆盖所有数值溢出情形。 |

核查依据如下。

- A-029 的[补丁第 24–38 行](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.110/maintainer/A-029-r1.patch#L24-L38)调用的是[读取根对象](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/Miragent-A120/cases/A-029/source/capnp-0.23.1/src/message.rs#L290-L293)。[指针读取接口](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/Miragent-A120/cases/A-029/source/capnp-0.23.1/src/any_pointer.rs#L65-L74)区分读取为指定类型和遍历子对象。此项是对修复论证的保留，没有声称另一个 UB 已经被实测触发。
- A-033 的[调度条件与后续取值](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.110/maintainer/A-033-r2.patch#L79-L97)受 [Rust Option 的排序语义](https://doc.rust-lang.org/std/option/index.html#comparison-operators)影响。这里指出的是选取逻辑的缺口，没有声称在已有普通输入上实际发生了中止。
- A-036 的[越界返回值](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.110/maintainer/A-036-r1.patch#L15-L36)与[树删除逻辑中使用的 NIL 节点](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/Miragent-A120/cases/A-036/source/i_tree-0.9.0/src/tree.rs#L452-L469)共享存储。该意见涉及数据结构语义，不等于判定已经出现新的内存错误。
- A-052 的[新接口](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.110/maintainer/A-052-r1.patch#L74-L99)允许调用方显式处理失败。根据 [Rust Result 文档](https://doc.rust-lang.org/std/result/index.html)，忽略错误默认可能只得到警告。

## 3. 证据索引需要纠正

1. [P5.111 正式表中的 A-065、A-090](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/regression_review/P5.111/formal.jsonl#L82-L83)共 7 条配置把 r1 的运行成功与 r0 的构建拒绝关联在一起。直接读取成功回执内的 `build` ，可以找到匹配 r1 的四份成功构建。它们对应同一修复树和输入。无需因此撤销这两题的通过记录。按 [7 条替换关系](fix-links-7.csv)的 `binding` 匹配，`published_build` 是旧引用，`observed_build` 是应使用的引用。
2. 这两题的 `ordinary.dev`、`ordinary.release` 指向旧版。应以 `ordinary.revision_checks` 中的 r1 回执为本版主记录，旧版留作历史。A-065 的旧 Linux 补充检查也要标明修订。[普通回执对应表](controls-68.csv)
3. P5.109 的 23 条配置共引用 14 份独立构建记录，均未收入 P5.111 自身的回执索引，可在 P5.108 找回。更正 7 条错链后应重新收集所需摘要。A-008 的两项为兼容工具链配对，运行回执自带元数据，没有独立的同环境构建键，不能将首轮构建说成兼容配置的构建证明。[33 条运行对照表](build-links-33.csv)
4. P5.110 新增 5 题的补丁路径需要按来源阶段解析。以 P5.111 为相对根目录会找不到文件。交接建议统一从仓库根目录寻址。[110 题表](review-110.csv)已给出统一相对路径。
5. P5.111 自带校验器能核对文件摘要及冲突证据，但几项总数是与写死的常量比较，无法发现上述错链。后续应从原始绑定重新分组，校验每个运行回执及其构建回执中的修订、源码树、输入和状态。

补丁复建另做了编辑行范围的静态比较。A-016、A-052、A-060 和 A-093 的候选中有修改片段与冻结模型视图的只读行或插入边界重合。A-093 有两版。维护者补丁可以作为修复对照。要将其当作模型可提交的结果，需另按实际评分接口验证。表中的 `changed_chunks_to_check` 是文本差异筛查，不能当作正式评分器的拒绝结论。

## 4. 其余 20 题如何处理

**17 题转编译差分候选，保留 8 道并发题。** 17 题有 29 个目标、52 项编译拒绝记录。A-057 已包含其中。按现有 [编译差分协议](https://github.com/jiuxiyan/Miragent-Dataset/blob/e6dcc6708039c6c19682ec666bfec9977ba80a29/evaluation/execution/repair/COMPILE.md)，须单独固定目标拒绝原因、合法调用对照和未公开回归。禁止靠无关编译错误、删接口或整体禁用功能得分。A-063、A-083 的普通回归用独立替代输入，需单列。即使全部校准，也应与运行修复率分开报告。

核查 29 份冻结目标源码的文本后，只有 7 个编号至少一份文件命中 `compil`、`reject`、`编译` 或 `拒绝`。所引英文整句的规范化匹配仅见于 A-068 的一份文件。词项匹配只用于复查文字出处，不用于推断所有作者意图。17 题的共性是现有修复被编译器拒绝，不能由此推断所有潜在修复必然失败。[Rust 的编译失败测试](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html#compile_fail)也有自己明确的判定条件。

| 剩余编号 | 处理建议 |
|---|---|
| A-022 | 单列依赖修复。允许在新版本纳入已定位的派生依赖，固定其他依赖及原始输入。不要笼统称为接口契约冲突，也不要把换锁后的成功回填旧版。 |
| A-046 | 保留 2/4。可将两个子目标分别报告，不把一题算作两题。若采用保护性中止的判断方式，须另立版本。Rust 的 [Index 契约](https://doc.rust-lang.org/std/ops/trait.Index.html)允许越界时 panic。 |
| A-093 | 保留 r0 中止和 r1 编译拒绝。归档适配层保持冻结。若修改接口约束或异常语义，应另建有明确对照的变体。 |

## 5. 再次核对

[review.py](review.py) 只读取本机已授权的仓库和受控证据，使用 Python 3.9 以上标准库。以下示例在当前报告目录中执行。将两个路径替换为实际位置，仓库需检出上述提交。可省略 `--out`，指定时应选择仓库和受控目录之外的全新目录。

```sh
python3 -I -B review.py --repo /path/to/Miragent-Dataset \
  --controlled /path/to/Miragent-A120-private --out ./recount
```

该脚本会重算 [counts.json](counts.json)、[review-110.csv](review-110.csv)、[build-links-33.csv](build-links-33.csv) 与 [controls-68.csv](controls-68.csv)。其余表为本次独立检查结果。脚本不执行原题、补丁或模型，不会将收录与否改写回仓库。
