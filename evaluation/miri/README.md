# Miri v1 的来源、筛选与核验

[409 题新版评测入口与准入进度](review-409/PROGRESS.md) · 功能评测复验中，旧版计数仅供对照。


[读取与导出](../../Miragent-Miri/README.md) · [逐题表](v1/index.zh.csv) · [离线查看页](v1/index.html) · [统计](v1/summary.json) · [排除记录](v1/exclusions.csv) · [校验和](v1/SHA256SUMS)

## 上游版本

2026-03-01 的 [rust-lang/miri 提交 2cab98f](https://github.com/rust-lang/miri/commit/2cab98f640cf916892286079ba58949d71fc639b) 与本地历史归档的整个 `tests` 目录对象相同。选取这个内容匹配的提交作为版本锚点。原始下载可能来自具有相同目录对象的其他提交。

| 上游目录 | Git tree | 本次保存内容 |
|---|---|---|
| `tests` | `4aeda95e989665a17db4cfa8b717f9500273bcf2` | 仅用于来源比对 |
| [tests/fail](../../Miragent-Miri/upstream/tests/fail) | `3c92e798d8478346b796d82e69c100cb84f13776` | 503 个 .rs、558 个 .stderr |
| [tests/utils](../../Miragent-Miri/upstream/tests/utils) | `ecd875e34cc2ee8cc7367ad57a58a17a823626bd` | 8 个 .rs |

本地历史实验材料的 `datasets_miri` 与上表 `tests/fail` 的目录对象也一致。原件未格式化，授权文本来自同一提交。公开核验器自行计算 Git blob 与 tree 哈希，无需本地存在上游仓库。源文件另记 SHA-256。

另对照 [2026-12-19 的上游提交 4914956](https://github.com/rust-lang/miri/tree/4914956fcc9f1e0f1965e4b1ef79b757d40a1152/tests/fail)。该版有 566 个 Rust 文件。按路径和 Git blob 比较，388 个未变，102 个同路径有改动，13 个原路径消失，76 个路径新增。历史 438 题中分别有 356、75、7 题原样保留、内容变更、原路径消失。没有按文件名推断重命名关系，也没有把新增路径混入历史集。

[差异表](v1/upstream-diff.csv) 可由[上游对象清单](evidence/upstream-20261219.ls-tree)重建。在 rust-lang/miri 的 Git 检出中运行以下命令可核对相应输入。

```sh
git rev-parse 2cab98f640cf916892286079ba58949d71fc639b:tests/fail
git rev-parse 2cab98f640cf916892286079ba58949d71fc639b:tests/utils
git ls-tree -r 4914956fcc9f1e0f1965e4b1ef79b757d40a1152:tests/fail
```

## 如何确定成员

1. **初筛 503 → 438**。仅枚举 `tests/fail` 下的 Rust 文件，不含 `fail-dep`、`native-lib`、`genmc` 等并列测试集。复用历史单文件筛选规则，按首次命中记录原因。29 个在排除目录，12 个按文件名排除，3 个未匹配到 main，21 个匹配到外部声明块。精确名单和正则表达式见 [corpus.py](corpus.py)。
2. **语义范围 438 → 423**。用冻结于 2026-07-30 的语义清单逐题比对 `case_id`、来源路径、字节数、SHA-256 和编译配置。全部 423 题均有 P 级检查。其余 15 题保持历史实验身份，按本次复核归为平台支持 6 题、特意终止 5 题、接口契约 2 题、缺少有效成功路径 2 题。[逐题研判](evidence/semantic-exclusions.csv) 是对本次范围的说明，未来可另行设计检查。
3. **配置按题展开**。一题有多个 revision 时，保留其原顺序和对应的预期输出。438 题中 389 题为单配置，47 题有两个配置，2 题有三个配置，共 489 个 UI 配置。语义子集对应 472 个 UI 配置。两种口径均按题统计。
4. **相同输入一起划分**。删除行注释、空行及各行首尾空白后按字节分组。M-242 与 M-243 同组，M-274 与 M-361 同组。两对题的官方运行要求有差别，因此保留各自题号。438 题有 436 个输入组，423 题有 421 个输入组。只去掉注释并保留空行的导出文件有 437 种不同的入口摘要。该分组无法识别变量改名等更复杂的相似代码。

## 官方预期与实测的区别

按每份官方 `.stderr` 的第一条错误分类。下表前两列按源文件计，最后一列按配置计。49 道多配置题中，M-373 的两份预期分别为不支持的操作和未定义行为。

| 首条错误 | 历史集题数 | 语义子集题数 | 历史集 UI 配置数 |
|---|---:|---:|---:|
| 未定义行为 `ub` | 419 | 409 | 470 |
| 异常终止 `abort` | 6 | 2 | 6 |
| 泄漏 `leak` | 5 | 5 | 5 |
| 编译期错误 `rustc` | 4 | 3 | 4 |
| 不支持的操作 `unsupported` | 2 | 2 | 3 |
| 死锁 `deadlock` | 1 | 1 | 1 |
| 配置间不同 `mixed` | 1 | 1 | — |
| 合计 | 438 | 423 | 489 |

`--only-ub` 只取表中第一行。上游 [UI 测试驱动](https://github.com/rust-lang/miri/blob/2cab98f640cf916892286079ba58949d71fc639b/tests/ui.rs) 另有全局参数和平台规则。M-055 排除 64 位与特定 MIPS 目标，M-126 至 M-128 有架构要求。M-055 通过独立参考实现的局部语义检查，并不说明原题可以在 64 位主机上按官方配置运行。6 题引用同一组辅助模块。历史规则只能重建选题范围，不能保证每个文件单独编译运行。

本次没有执行原始失败入口，也没有评估模型修复率。正式报告修复结果前，应另行锁定目标、工具链与适用配置，核验原始诊断，并区分通过、失败和不可评测。请勿把缺少配置、编译失败或超时算作修复成功。

## 语义校准

2026-12-20 在 `aarch64-apple-darwin` 使用与冻结记录一致的 Miri 构建 `4f14395c37` 复核。完整编译器提交、Cargo 与 Miri 版本、评测器及三份冻结材料的摘要见 [summary.json](v1/summary.json)。本次复核针对评测端的参考实现和预先存在的错误对照，未使用任何模型输出。

- **423 份参考实现通过 601/601 个语义配置**。逐配置核对实际执行的测试数，合计有 1,269 个独立留出测试，按测试定义计一次。每个配置都要求对应测试全过且没有忽略项。
- **1,692 个错误对照均未通过**，每题 4 个，跨配置共 2,404 次运行。按对照统计，1,510 个在全部配置下出现测试失败，107 个在全部配置下出现 Miri 诊断，70 个均在编译阶段失败，5 个在不同配置下分别出现测试失败和 Miri 诊断。按单次运行统计，这三类结果分别为 2,145、148 和 111 次。编译失败不能证明语义断言有效。
- **422 题**至少有一个错误对照在全部配置下出现测试失败。其中 282 题的四个错误对照均达到这一条件。M-109 的四个对照均在编译阶段失败，缺少运行到断言的反例。该题仍属于原冻结子集。
- **P 级覆盖有边界**。每题只验证特定函数、类型布局或局部不变量在有定义输入上的行为。没有任何一题被标为全程序语义等价。原始试题、参考修复和检查在评测中承担不同角色。留出测试只用于最终提交后的独立评测，不向方法反馈。

公开记录只保留[每题计数](evidence/calibration.csv)。[回执核对代码](calibration.py) 使用退出码和实际测试摘要区分失败阶段，拒绝超时、未知失败、漏跑、成功的错误对照及重复对照。私有测试、参考修复、对照源码、运行日志和评测器保留在维护端。公开命令可以验证记录的一致性，无法独立重放私有测试。

## 文件与键

| 文件 | 内容 |
|---|---|
| [cases.jsonl](v1/cases.jsonl) | 438 行。按上游相对路径排序分配 M-001 至 M-438。用 `id` 关联各表。原 `case_id` 删除 .rs 后用双下划线连接路径，供历史材料对齐 |
| [variants.jsonl](v1/variants.jsonl) | 489 行。联合键为 `id`、`revision`。无 revision 时取 null。`flags` 为文件级与该 revision 声明的参数，`sha256` 对应 `stderr` |
| [semantic.jsonl](v1/semantic.jsonl) | 423 行。保留源文件指纹、P 级标记、测试数、语义配置数和四类对照计数，带 _runs 后缀的字段按单次运行统计。用 `id` 回连题面 |
| [groups.csv](v1/groups.csv) | 438 行。`input_group` 取同组最小编号，`input_sha256` 为导出主文件的摘要 |
| [index.zh.csv](v1/index.zh.csv) · [index.html](v1/index.html) | 全部 503 个文件。初筛排除项无 M 编号，可按路径和 `case_id` 查询 |
| [exclusions.csv](v1/exclusions.csv) | `initial` 65 项，`semantic` 15 项。后者属于历史集 |
| [upstream-diff.csv](v1/upstream-diff.csv) | 两个快照之间有差异的 191 个相对路径及 Git blob |
| [summary.json](v1/summary.json) | 来源版本、历史与语义范围、按目录及预期错误计数、语义校准统计 |

`cases.jsonl` 的 `source` 与 `variants.jsonl` 的 `stderr` 均相对 [Miragent-Miri/upstream](../../Miragent-Miri/upstream)。`category` 取首级目录，根目录用 `_root`，不等同于错误类型。`directives` 保留原文件中的 revision、编译参数和平台约束。分析数据时需同时读取通用参数与分配置参数。以 `variants.jsonl` 为准时无需重复拼接。

## 复核与维护

在仓库根目录运行。生成操作只重建本目录下的 `v1`，无需网络、模型或 Rust 工具链。

```sh
python3 -I -B evaluation/miri/dataset.py verify
python3 -I -B evaluation/miri/test_dataset.py
python3 -I -B evaluation/miri/dataset.py build
git diff --exit-code -- evaluation/miri/v1
```

拥有原始受控材料的维护者可额外比对既有回执。两个目录分别指向冻结语义套件与本次 423 个逐题 JSON 回执所在目录。此命令只读，不生成或公开测试。

```sh
python3 -I -B evaluation/miri/dataset.py verify --controlled "$PRIVATE_SUITE" --receipts "$CALIBRATION_RECEIPTS"
```

若更换上游快照、成员资格或语义检查，应独立记录下一版本与题号对应关系，保留本版本的输入摘要和统计范围。
