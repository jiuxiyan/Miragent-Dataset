# Miragent Real-world Dataset · P5.127 交接快照

**当前正式集 90 题。旧 62 题本次新增 0 题。** 以 P5.123 的正式清单为固定基线。历史版本中的 110、114 和 120 表示各自的筛选或评测范围。后续从 P5.128 追加独立记录。

[下一位 Agent 的完整任务](P5.127/PROMPT.md) · [执行计划](P5.127/PLAN.md) · [准入要求](P5.127/REQUIREMENTS.md) · [逐题表 CSV](P5.127/worklist.zh.csv) · [机器台账](P5.127/worklist.jsonl) · [旧题输入](../../Miragent-L62/README.md)

## 计分和待办

| 分层 | 题量 | 解释 |
|---|---:|---|
| [冻结 90](frozen90/formal.jsonl) | 90 | 84 个隔离组、132 个目标、256 项配置。与 [P5.123](../execution/regression_review/P5.123/formal.jsonl) 的正式记录逐字节相同 |
| 旧题已收录别名 | 9 | 指向 9 个既有 A 编号，不重复加分 |
| 旧题维持排除 | 5 | 对应历史排除的 4 个 A 编号，保留追溯 |
| 待核验，有候选发行对照 | 30 | 含 2 题标准库，优先查原始工程证据及同一修复全目标结果 |
| 待核验，缺已锁定的发行对照 | 18 | 需要防御性参考修复与完整工程证据 |

旧集确有 62 份源码输入和 62 张任务卡，60 题来自 crates.io，2 题来自 rust-src。28 题按旧审计指定的版本取回，34 题由发行范围推定。推定版本仍需查证。包名校正实例包括 [chttp](https://rustsec.org/advisories/RUSTSEC-2019-0016.html) 和 [tremor-script](https://rustsec.org/advisories/RUSTSEC-2021-0111.html)。普通包按 [Cargo 索引](https://doc.rust-lang.org/cargo/reference/registry-index.html) 的校验值验包，标准库按对应 Rust 发行清单验包。原始包和对照分别按内容复用，62 题对应 54 份独立原版，44 题对应 40 份独立对照。未把任何发行版直接当成通过的修复。

V2 旧函数记录包含 68 个登记目标，其中 66 项有 UB 诊断，2 项只见前置条件中止。另有 74 项普通检查和 2 项额外检查。旧函数参考在两个验证设置下的逐项结论一致，按 144 个不同检查计，111 通过、21 其他失败、6 构建失败、3 泄漏、3 诊断。38 题全通过，24 题未全通过。48 题待办中对应 32 和 16。上述结果与完整工程正式准入分开统计。

## 在全新检出中验证

从仓库根目录运行。只需 Python 3.9 或更高版本和标准库。普通检查校验冻结表、成员、计数、任务卡和归档摘要。深度检查逐包核对展开后的文件、清单及树摘要。还原时目标目录必须尚不存在，父目录已存在且位于仓库外。过程离线，不调用 Cargo，不运行归档代码。

```sh
python3 -I -B evaluation/realworld/verify.py
python3 -I -B evaluation/realworld/verify.py --deep
python3 -I -B evaluation/realworld/verify.py --restore ../Miragent-L62-restored
```

还原后原版位于 `Miragent-L62/cases/L-xxx/source/`，上游对照在平级 `upstream-comparisons/`。旧版本含已知缺陷，仅用于授权的受控研究。还原本身不构成原版或修复版运行证据。不要把整个仓库直接作为模型输入。

同机已有受控资料时可加做以下两项。第一项核对旧函数侧 62 组工程绑定和 288 份参考运行的输出摘要，第二项核对 P5.123 的原有证据。换机器缺少受控目录时只报告公开检查结果。

```sh
python3 -I -B evaluation/realworld/verify.py --controlled ../Miragent-A120-private
python3 -I -B evaluation/execution/regression_review/P5.123/verify.py --controlled ../Miragent-A120-private
```

## 从哪里接手

- [冻结签封](frozen90/seal.json)、[90 题的准入表](frozen90/admitted.jsonl) 和 [256 项配置](frozen90/requirements.csv) 单独维护。签封基线为提交 `6b863fc1d44872821eaf5a045d3ada76cc88101e`。不改变早期文件。
- [去重关系](legacy62/scope.jsonl)、[包版本和公告](legacy62/sources.jsonl)、[源码树与工程绑定](legacy62/engineering.jsonl)、[94 份归档索引](legacy62/archive-index.jsonl) 和 [上游许可](../../Miragent-L62/NOTICES.md) 支持逐题追溯。索引中的文件路径相对仓库根。telemetry 原包的 Cargo.toml 存在两份相同成员，校验器在验证内容完全一致后只还原一次。
- [旧函数证据索引](legacy62/function-records.jsonl) 只含来源哈希、选择器摘要、分类和结果。旧 V2 输入如在原工作区可用，按 `cve_safe_func_synth_without_data_race_v2/<CVE>/` 中的文件哈希核对，不要把它们自动作为真实 crate 测试。L-049 的旧元数据摘要不同，源码与测试摘要一致。
- [历史工程线索](legacy62/history.jsonl) 记录 B103、B112、B113、B116 等来源。授权历史卷在原项目的 `Miragent-Dataset/Miragent-Recovered-All-Materials/materials/`。按压缩包成员名和单行 SHA-256 查原件。B103 的两套记录已读回并核对日志摘要，最终范围与待办目标不一致。B112、B113、B116 的包名和哈希来自历史登记，尚未在本次交接中验证原始整包。L-019 有归因问题，L-037 未运行。
- [交接文件摘要](P5.127/SHA256SUMS) 覆盖本轮两个新增目录中的锁定文件。键为相对仓库根的路径。未来阶段写到新目录，不覆盖本次交接快照。历史原始运行日志、私有评测器及答案、未绑定的触发程序都没有随交接包公开。
