# A120 原包基线与核验记录

## 现行交付 · P5.139

[119 题统一入口](realworld/P5.139/README.md) · [总表](realworld/P5.139/index.zh.csv) · [fr-7 评分协议](realworld/P5.137/README.md)。默认评测范围为 119 题、111 组、172 个目标、456 项配置，尚未运行模型。下列 A120 材料保留作历史记录。

## 历史 P5.111 独立复核 · 下一阶段 P5.112

[交接入口](execution/regression_review/P5.111-review/README.md) · [复核报告](execution/regression_review/P5.111-review/evidence/README.md) · [P5.112–P5.120 执行计划](execution/regression_review/P5.111-review/PLAN.md) · [完整提示词](execution/regression_review/P5.111-review/PROMPT.md) · [23 题工作表](execution/regression_review/P5.111-review/evidence/worklist-23.zh.csv)

**已收录 90/110，建议暂时冻结 87 题。** A-029、A-033、A-036 的参考实现需复核。原待办 20 题中，17 题转入编译差分候选，3 题单独处理。P5.112 先核对 A-065、A-090 的 [7 条跨修订引用](execution/regression_review/P5.111-review/evidence/fix-links-7.csv)。本次交接没有改变正式数量，也没有测量模型修复率。

## 历史收录快照 · 2026-12-17 · P5.111

[最终总表与冲突证据](execution/regression_review/P5.111/README.md) · [正式 90 题](execution/regression_review/P5.111/formal.jsonl) · [冲突 20 题](execution/regression_review/P5.111/pending.jsonl) · [110 题台账](execution/regression_review/P5.111/ledger.zh.csv) · [统计清单](execution/regression_review/P5.111/summary.json) · [进度表](execution/PROGRESS.md)

P5.95 的 76 题、P5.109 的 9 题和 P5.110 的 5 题合计 90 题。历史报告使用当时的分类，后续处理依据上方的独立复核和计划。

## 110 道运行题交接 · 2026-12-17 · P5.108

[交接要求](execution/regression_review/P5.108/README.md) · [接手提示词](execution/regression_review/P5.108/PROMPT.md) · [正式 76 题](execution/feasibility/P5.95/admitted.jsonl) · [待办 34 题](execution/regression_review/P5.108/queue-34.csv) · [110 题总表](execution/regression_review/P5.108/cases.jsonl) · [进度表](execution/PROGRESS.md)

**冻结正式基线为 76/110。** 另有 34 题待处理，其中 9 题已有全配置成功的候选，18 题编译受阻，6 题中止，1 题仍有 UB 诊断。请从 [维护分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/a110-maintainer-handoff) 接手。仅需数据索引时使用 [清单分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/a110-regression-verification)。未运行 Miragent。以下各节为历史快照，沿用各自的证据范围和计数规则。

## 运行题准入 · 2026-12-16 · P5.95

[核验结果](execution/feasibility/README.md) · [逐题页](execution/feasibility/P5.95/index.html) · [双端证据 76 题](execution/feasibility/P5.95/admitted.jsonl) · [建议使用 73 题](execution/feasibility/P5.95/recommended.jsonl) · [待补 34 题](execution/feasibility/P5.95/pending.zh.csv) · [执行计划](execution/feasibility/PLAN.md)

按原版在已记录环境下触发 UB 且参考修复通过原始目标计算，**历史准入 76/110，尚缺 34 题**。本轮对参考版独立普通功能进行实测，76 题中有 3 题需复核。没有重新运行原始故障目标或调用修复模型。以下较早版本的计数采用各自的统计范围。

## A120 · 修复评测 fr-6

[离线核对 120 题](execution/repair/P5.89/index.html) · [逐题清单](execution/repair/P5.89/status.zh.csv) · [运行期判分](execution/repair/SCORING.md) · [编译差分](execution/repair/COMPILE.md) · [复核说明](execution/repair/P5.89/README.md)

2026-12-16 · **110 道运行题按可信评测回执计分，另有 4 道编译差分题单独计分，6 道缺原入口。** 运行题中有 76 道双端校准、31 道缺成功对照、3 道的历史结果仅有具名汇总。修复率尚未测量。方法试验需要受控端的独立结果。下文保留正常回归与早期工作快照。

## A120 · 正常回归 Real-world v1.0

[离线筛选](execution/realworld/P5.72/index.html) · [114 条正式数据](execution/realworld/releases/v1.0/admitted.jsonl) · [120 题状态](execution/realworld/releases/v1.0/status.zh.csv) · [运行与限制](execution/realworld/P5.72/README.md) · [读取器和使用说明](execution/realworld/GUIDE.md)

2026-12-16 正式收录 114/120 题，覆盖 105 个隔离组。正常使用回归在旧版和参考版共 228 个端点复跑匹配。4 题具备内部修复计分条件，独立批准 0 题。未执行修复方法。下文保留早期恢复快照。

**早期恢复记录见[全量恢复报告](RECOVERY.md)及[新进度表](data/recovered/cases.csv)。** 下文保留补录前的历史口径。

**2026-12-14 更新**　[父清单核对结果](PARENT.md)和[120 条版本对校验表](data/endpoints.csv)已补充。父清单覆盖全部 69 条缺工程记录，11 条补到证据目录。以下为 12 月 13 日的基线记录。

截至 2026-12-13，原始数据为 [5d379b3](https://github.com/jiuxiyan/Miragent-Dataset/tree/5d379b3d0cdedc9852185ecca7e2ff4500eae921)。本目录对候选材料做派生整理，原始目录和 120 个样本保持不变。先看[完善计划](PLAN.md)，再按 [120 条进度表](data/readiness.csv)筛选下一步。**未冻结正式评测集。** 本次运行没有执行目标负例、参考端或自动修复。下列数字只描述有证据的准备进度。

## 核验结果

| 证据层级 | Case 数 | 工程数 | 解释 |
|---|---:|---:|---|
| 原包 | 120 | — | 112 个 crate、116 个不同归档。6,541 项 SHA-256 均通过，含 120 份归档和 5,743 份解压源码文件 |
| 找到原始工程 | 51 | 70 | 含多工程、重复副本和配置差异 |
| 已生成工作副本 | 41 | 56 | Cargo 的直接依赖声明逐项指向对应的 subject 目录 |
| 完整依赖解析命中 | 23 | 36 | 离线锁定解析后核对直接依赖包的名称、版本、本地清单路径及来源 |
| 所有纳入检查的工程均通过类型检查 | 18 | 31 个工程分别通过 | 18 条的全部 29 个工程通过。另有 A-086 的 2 个工程通过，1 个未通过 |
| 合法输入经 Miri 运行并符合断言和标准输出 | 9 | 9 | 每题仅运行一个预先核对的合法控制，使用当前设备环境 |
| 符合正式评分条件 | 0 | — | 缺同配置的目标诊断、参考端校准及已复核的评分依据。尚不能据此计算修复率 |

当前实验环境为 macOS arm64，rustc 1.94.0-nightly，提交 4f14395c3，Miri 0.1.0（4f14395c37），Cargo 1.94.0-nightly（3861f60f6）。原目录中相当一部分记录使用不同的 Linux 目标、工具链、profile 或检查模型。这里的本机测试只能证明所列配置下的结果。没有自动修改原始历史证据。

[逐工程回执](results/macos-arm64/preflight.csv)记录了 56 次声明检查、36 次完整解析、32 次类型检查及锁摘要。20 个工程缺离线依赖，另有 4 个工程完整解析后未进入仅含两个本地包的类型检查范围。A-008 类型检查沿用历史 lint 上限。A-042 两种 feature 配置均被保留，每种检查 6 个实际二进制入口，排除共享模块 common.rs。A-086 的 project-01 在本机类型检查未通过，需核对原工程和工具链，不能视为修复端预期编译拒绝。

[合法对照回执](results/macos-arm64/controls.jsonl)覆盖 A-005、007、008、019、020、062、073、074、117。均在旧版发布源码上以 dev profile 运行一次，保留命令、环境、输入源码摘要、退出码、标准输出及清理机器路径后的标准错误。此处没有用文件名推断所有控制都合法。例如 A-001 的历史比较项同样出现 UB，未作为通过对照使用。

## 文件与用途

| 文件 | 用途 |
|---|---|
| [cases.jsonl](data/cases.jsonl) | 120 条身份、来源、版本、候选轨道、共同来源分组及上游修复线索。用于内部评审 |
| [history.jsonl](data/history.jsonl) | 120 条目录中的旧版和参考端摘要、环境、重复控制、历史入口。摘要不可冒充原始 stderr |
| [projects.jsonl](data/projects.jsonl) | 70 个原始工程的文件、原始锁及配置摘要、绑定方式、额外本地依赖和特殊标志 |
| [recovery.csv](data/recovery.csv) | 69 条无原始工程记录，按回收优先级排序 |
| [readiness.csv](data/readiness.csv) | 按 case 计数的实测进度。staged、resolved、typechecked 三列均为工程数，未运行和失败分列见逐工程回执 |
| [stage.py](stage.py) | 从校验清单构建独立副本，保留测试源码与目标依赖原有 feature。不会调用 Cargo |
| [review.py](review.py) | 在仓库外为每题准备评审表，核验补录证据及人工准入条件。不会生成或执行测试 |

### 每题下一步

下表互斥，合计 120 条。原始工程缺失的 69 条由前三项组成。准备任务按实际材料分派，原归类不因本机能否构建而变化。

| readiness.next_step | 数量 | 需要解决的问题 |
|---|---:|---|
| trace_original | 54 | 有历史入口线索的运行期候选。先追溯历史入包的 26 条，再查其余 28 条 |
| trace_provenance | 11 | 回查父清单原始证据和归档映射，目录中缺入口字段 |
| compile_only | 4 | A-075、078、082、119 单列。旧端主证据为编译接受，Miri 合法控制不等于动态 UB |
| external_paths | 5 | A-010、018、050、083、115 还需取回 20 个不同的本地依赖版本，见 projects.jsonl 的 additional_local_deps |
| adapter_review | 5 | A-013、034、093、105、113 核对原测试适配和探针。A-113 的工程需要发布清单未声明的 feature |
| supply_locked_cache | 18 | 对照锁文件补齐离线依赖，不自动改版本 |
| check_additional_builds | 4 | A-015、046、101、120 需验证包含额外依赖的构建环境 |
| review_build_difference | 1 | 核查 A-086 的辅助工程，不改动原始测试规避编译错误 |
| validate_control | 9 | 已通过类型检查，待确认合法控制的角色与行为断言 |
| verify_target_and_reference | 9 | 合法控制已通过。下一步补目标诊断、独立参考证据和隐藏回归 |

### 追溯缺失原件

69 条都属于父清单，仓库基线的历史分支、PR #1 和发布记录中没有发现额外原始材料。优先找 `candidate-manifest-B20261116-172.jsonl` 及关联原始证据包。目录记录父清单 SHA-256 为 `3904f7a9c432a00ca504463e9d51a97bd00596e946a74ffdcbc19c057939b14f`。清单可能只有路径，仍需匹配的文件内容。

`recovery.csv` 的 priority 1 至 4 分别有 26、28、11、4 条。按 case_id 匹配，优先核对 historical_harness_hint。30 条路径显式含批次号，其中 28 条的 evidence_batch_hint 与 snapshot_batch 不同。例如 A-006 快照为 B20260923-021，原入口路径对应 B20260925-030。不要覆盖任一值。路径记录属历史线索，不能直接执行。后补入口须保留来源、摘要及与原目标一致性的审核结果。

### 评测口径与输入隔离

运行时的 116 条中，25 条历史参考端对原负例编译拒绝，其余 91 条未确认这一编译门。另 4 条编译期候选也有参考端编译拒绝。应分别检查预期诊断和合法客户代码。A-033 的历史安全 panic、A-093 的同退出码不同语义、A-067 的功能变化都需要单独的行为判据。A-015 的增强检查和 A-117 的 profile 差异不可合并。9 条没有明确 fixed_version 的样本只保留 reference_endpoint。

同一仓库、源码哈希、crate 或已知修复提交的记录按连通分量生成 split_group，共 110 组。A-039 至 041 的同一修复应再确认是一题多场景还是不同任务。分组仅作隔离，不宣称根因相同。恢复集只覆盖 48 个历史批次中的 12 个，追加批次占 31/51。不能向全部 120 条外推。

**模型不可直接访问整仓、评审表或工作目录的父目录。** 单题工作副本中 subject 是被修源码，checks 和 staging.json 由评测端保管。可见材料应采用中性任务名、审核后的源码、清理路径的旧版诊断、可改范围和行为要求。若研究设计还提供入口，需单独审查并对所有方法等量提供。原始工程注释、目录、A 编号、版本对和修复链接会透露答案。注意工作副本自身不等于已完成脱敏的输入包。

## 验证与补录

从仓库根目录执行。索引生成需要 Node.js 18 或更新版本。Python 推荐 3.11 或更新版本，3.9 和 3.10 需安装 tomli。下列检查不执行 Rust 程序。

```sh
node evaluation/build.mjs --check
python3 evaluation/verify.py
python3 evaluation/test_dataset.py
```

`build.mjs` 不带 --check 可重新派生基础索引。`verify.py --write` 从已保存回执重新生成本快照的进度表。verify.py 固定本版数量、目录与摘要，新增证据请另存版本。以下命令示例使用新的仓库外目录，预检和对照需具备相应工具链及本地依赖缓存。第二行仅对包含目标与测试工程且无构建脚本和过程宏的项目做类型检查。第三行只执行九项白名单合法输入。

```sh
python3 evaluation/stage.py all ../a120-work
RUSTUP_TOOLCHAIN=nightly python3 evaluation/preflight.py ../a120-check.csv --check-local
RUSTUP_TOOLCHAIN=nightly python3 evaluation/controls.py ../a120-controls.jsonl
python3 evaluation/review.py init ../a120-review
python3 evaluation/review.py check ../a120-review
```

nightly 是本机工具链别名，不保证在别的机器上指向相同版本。比较结果前应核对回执中的完整版本。工作副本不复制旧构建缓存与失效的源替代目录。A-011、017、022 将目标的注册表依赖改绑经过校验的本地工作树。A-059 仅修正工作锁的工程名。A-073、117 的四份新锁由 Cargo 1.91.0 在离线环境生成，仅包括工程和对应本地目标，保存在 locks 目录。均未改写原始锁。

在私有评审目录按 A 编号填写 record.json。witness、original_report、visible_diagnostic、reference.receipt 都是含 file 和 sha256 的对象，路径相对本条目录。legal_controls 与 hidden_regressions 为数组，每项含 assertion、passed 和同格式 receipt。环境显式列出工具链、平台、profile、features、flags、种子和重复次数。approved 与 inputs_redacted 只能由审核人确认后填写。review.py 只检验完整性、一致性与部分泄漏特征，不能证明证据真伪或自动判定补丁正确。未填写记录全部保留在 held。已审候选按轨道及 split_group 汇总后再独立冻结。
