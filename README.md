# Miragent-Dataset

## Miragent Real-world Dataset · P5.145 · 119 题语义验收

**119 题均增加独立编写的普通功能检查。** 默认版 fr-7 保留 124 个语义子项。显式选择 fr-8 时，另有 126 个正常行为保持项和 1 个纠正项，共 251 个必过子项。题量、111 个计分组、172 个目标、456 项目标配置与方法输入保持一致。未运行 Miragent，暂无方法修复率。

[验收结果和限制](evaluation/realworld/P5.145/README.md) · [离线复核页](evaluation/realworld/P5.145/index.html) · [119 题变更](evaluation/realworld/P5.145/index.zh.csv) · [172 个目标](evaluation/realworld/P5.145/coverage.zh.csv) · [配置对应表](evaluation/realworld/P5.145/requirements.csv) · [fr-8 交接协议](evaluation/realworld/P5.145/PROTOCOL.zh.md)

使用完整检出及 Python 3.9+ 可离线复核公开记录。实际测试、依赖缓存及原始回执只存放在维护端。静态核验、普通功能控制与方法成绩分别报告。

~~~sh
python3 -I -B evaluation/realworld/dataset_fr8.py verify --deep
python3 -I -B evaluation/realworld/rw119/semantic/test_release.py
~~~

## 正式题集及默认评分 · P5.139 · fr-7

**正式集 119 题，111 个计分组，106 个 crate，172 个目标，456 项目标配置。** 每题另有一项普通功能判据。原冻结集 90 题和旧题新增 29 题全部纳入默认评分清单，未运行 Miragent，尚无模型修复率。

[统一交付说明](evaluation/realworld/P5.139/README.md) · [119 题总表](evaluation/realworld/P5.139/index.zh.csv) · [离线查看页](evaluation/realworld/P5.139/index.html) · [机器清单](evaluation/realworld/P5.139/tasks.jsonl) · [逐配置表](evaluation/realworld/P5.139/requirements.csv) · [留出检查](evaluation/realworld/P5.136/) · [评分协议](evaluation/realworld/P5.137/) · [隔离映射](evaluation/realworld/P5.138/)

在本分支 `codex/realworld-legacy62-handoff` 的仓库根运行以下命令。公开核验和清单导出只需要 Python 3.9+ 标准库。离线查看页可下载后直接打开。

```sh
python3 -I -B evaluation/realworld/dataset.py verify --deep
python3 -I -B evaluation/execution/repair/score.py suite
```

数据使用者请从 [P5.139](evaluation/realworld/P5.139/) 读取现行表。方法端只使用 `dataset.py export` 产生的隔离投影。原始归档、参考、评测台账和受控资料分开保管。223 项配置沿用历史记录，未对全部原题作同环境复跑。按题统计，按组另报宏平均。

[准入基线](evaluation/realworld/P5.134/) · [回执与修订更正](evaluation/realworld/P5.135/) · [旧 62 题最终去向](evaluation/realworld/P5.139/legacy62.csv)。下文保留不同口径的历史材料，P5.127 的目录说明和校验器属于签封快照。

## 历史执行计划 · 旧集 46 题正式准入

P5.128–P5.134 已完成旧 46 题的处置，29 题准入、1 题归并、16 题受阻关闭。以下是原执行安排。

[完整 Prompt](evaluation/realworld/plan46/PROMPT.md) · [执行计划](evaluation/realworld/plan46/PLAN.md) · [46 题逐题工作表](evaluation/realworld/plan46/queue.zh.csv) · [与原集对齐的交付格式](evaluation/realworld/plan46/FORMAT.md) · [台账检查工具](evaluation/realworld/plan46/check.py)

## Miragent Real-world Dataset · P5.127 交接快照

**正式 90 题保持不变，旧 62 题新增 0 题。** P5.127 统计的是当时范围，后续按上方 46 题队列执行。下方 P5.111 及更早的数字与计划保留作历史记录。

[当前状态与离线核验](evaluation/realworld/README.md) · [62 个工程输入](Miragent-L62/README.md) · [逐题表](evaluation/realworld/P5.127/worklist.zh.csv) · [准入要求](evaluation/realworld/P5.127/REQUIREMENTS.md) · [P5.127 历史计划](evaluation/realworld/P5.127/PLAN.md) · [历史交接 Prompt](evaluation/realworld/P5.127/PROMPT.md)

## P5.111 独立复核 · 下一阶段 P5.112

[交接入口](evaluation/execution/regression_review/P5.111-review/README.md) · [复核报告](evaluation/execution/regression_review/P5.111-review/evidence/README.md) · [P5.112–P5.120 执行计划](evaluation/execution/regression_review/P5.111-review/PLAN.md) · [完整提示词](evaluation/execution/regression_review/P5.111-review/PROMPT.md) · [23 题工作表](evaluation/execution/regression_review/P5.111-review/evidence/worklist-23.zh.csv)

**已收录 90/110，建议暂时冻结 87 题。** A-029、A-033、A-036 的参考实现需复核。原待办 20 题中，17 题转入编译差分候选，3 题单独处理。P5.112 先核对 A-065、A-090 的 [7 条跨修订引用](evaluation/execution/regression_review/P5.111-review/evidence/fix-links-7.csv)。本次交接没有改变正式数量，也没有测量模型修复率。

## 历史收录快照 · 2026-12-17 · P5.111

[最终总表与冲突证据](evaluation/execution/regression_review/P5.111/README.md) · [正式 90 题](evaluation/execution/regression_review/P5.111/formal.jsonl) · [冲突 20 题](evaluation/execution/regression_review/P5.111/pending.jsonl) · [110 题台账](evaluation/execution/regression_review/P5.111/ledger.zh.csv) · [统计清单](evaluation/execution/regression_review/P5.111/summary.json) · [进度表](evaluation/execution/PROGRESS.md)

P5.95 的 76 题、P5.109 的 9 题和 P5.110 的 5 题合计 90 题。历史报告使用当时的分类，后续处理依据上方的独立复核和计划。

## 110 道运行题交接 · 2026-12-17 · P5.108

[交接要求](evaluation/execution/regression_review/P5.108/README.md) · [接手提示词](evaluation/execution/regression_review/P5.108/PROMPT.md) · [正式 76 题](evaluation/execution/feasibility/P5.95/admitted.jsonl) · [待办 34 题](evaluation/execution/regression_review/P5.108/queue-34.csv) · [110 题总表](evaluation/execution/regression_review/P5.108/cases.jsonl) · [进度表](evaluation/execution/PROGRESS.md)

**冻结正式基线为 76/110。** 另有 34 题待处理，其中 9 题已有全配置成功的候选，18 题编译受阻，6 题中止，1 题仍有 UB 诊断。请从 [维护分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/a110-maintainer-handoff) 接手。仅需数据索引时使用 [清单分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/a110-regression-verification)。未运行 Miragent。以下各节为历史快照，沿用各自的证据范围和计数规则。

## 运行题准入 · 2026-12-16 · P5.95

[核验结果](evaluation/execution/feasibility/README.md) · [逐题页](evaluation/execution/feasibility/P5.95/index.html) · [双端证据 76 题](evaluation/execution/feasibility/P5.95/admitted.jsonl) · [建议使用 73 题](evaluation/execution/feasibility/P5.95/recommended.jsonl) · [待补 34 题](evaluation/execution/feasibility/P5.95/pending.zh.csv) · [执行计划](evaluation/execution/feasibility/PLAN.md)

按原版在已记录环境下触发 UB 且参考修复通过原始目标计算，**历史准入 76/110，尚缺 34 题**。本轮对参考版独立普通功能进行实测，76 题中有 3 题需复核。没有重新运行原始故障目标或调用修复模型。以下较早版本的计数采用各自的统计范围。

## A120 · 修复评测 fr-6

[离线核对 120 题](evaluation/execution/repair/P5.89/index.html) · [逐题清单](evaluation/execution/repair/P5.89/status.zh.csv) · [运行期判分](evaluation/execution/repair/SCORING.md) · [编译差分](evaluation/execution/repair/COMPILE.md) · [复核说明](evaluation/execution/repair/P5.89/README.md)

2026-12-16 · **110 道运行题按可信评测回执计分，另有 4 道编译差分题单独计分，6 道缺原入口。** 运行题中有 76 道双端校准、31 道缺成功对照、3 道的历史结果仅有具名汇总。修复率尚未测量。方法试验需要受控端的独立结果。下文保留正常回归与早期工作快照。

## A120 · 正常回归 Real-world v1.0

[离线筛选](evaluation/execution/realworld/P5.72/index.html) · [114 条正式数据](evaluation/execution/realworld/releases/v1.0/admitted.jsonl) · [120 题状态](evaluation/execution/realworld/releases/v1.0/status.zh.csv) · [运行与限制](evaluation/execution/realworld/P5.72/README.md) · [读取器和使用说明](evaluation/execution/realworld/GUIDE.md)

2026-12-16 正式收录 114/120 题，覆盖 105 个隔离组。正常使用回归在旧版和参考版共 228 个端点复跑匹配。4 题具备内部修复计分条件，独立批准 0 题。未执行修复方法。下文保留早期恢复快照。

## 早期 A120 评测准备进度

[逐题评审说明与首批复核](evaluation/adjudication/README.md) · [全量材料对照](evaluation/adjudication/material-map.csv) · [120 条复核分工](evaluation/adjudication/routing.csv) · [53 条判据草案](evaluation/adjudication/review.jsonl)

[最新核验报告](evaluation/RECOVERY.md) · [逐条进度](evaluation/data/recovered/cases.csv) · [49 条优先复核项](evaluation/data/recovered/review-queue.csv) · [参考版本归档](evaluation/data/recovered/reference-archives.csv)

120 条候选中已核对 114 条历史入口，其中 113 条有原工程，A-045 有构建器留存的清单和回执。所有版本对均有匹配的发行归档。正常输入对照有 15 条旧端通过、11 条双端通过，仍未冻结评分集。数据包含评测端证据，须与模型输入隔离。

[完善计划](evaluation/PLAN.md) · [原包基线](evaluation/README.md) · [父清单](evaluation/PARENT.md) · [版本表](evaluation/data/endpoints.csv)

## 原始材料

- [A级数据集全量目录（120条）](Miragent%20A级数据集全量目录（120条）.md)
- [Miragent-A120 统一输入包](Miragent-A120/README.md)：与 A-001 至 A-120 一一对应，包含 120 条 case 的漏洞版本源码归档、解压源码及元数据；其中 51 条含恢复的原始 harness，69 条的原始触发程序未恢复。

输入包提供 [索引](Miragent-A120/index.csv)、[JSONL 清单](Miragent-A120/input_manifest.jsonl)、[覆盖统计](Miragent-A120/package_coverage.json)及[缺失触发程序清单](Miragent-A120/missing_trigger_files.csv)。同一 crate 的独立 case 保留各自编号和目录。

该包是输入材料集合，未包含修复版本或参考补丁，也未重新执行编译、Miri 或 repair。原始 harness 的 Cargo 路径可能需要重定位，私有插桩入口可能依赖原实验源码；具体边界见输入包 README。
