# Miragent Real-world Dataset · P5.139

**119 道运行题，106 个 crate，111 个计分组，172 个目标，456 项配置。** 默认评分版为 fr-7。以 [P5.134](../P5.134/) 的正式成员为准，建设期间新增 0、撤回 0。原 90 题的历史行保持不变。没有运行 Miragent，没有方法得分。

[离线查看页](index.html) · [逐题表](index.zh.csv) · [机器清单](tasks.jsonl) · [逐配置表](requirements.csv) · [普通功能判据](heldout.jsonl) · [评分合同](suite.json) · [切分映射](units.csv) · [旧题去向](legacy62.csv) · [版本信息](manifest.json) · [文件摘要](SHA256SUMS)

## 先选入口

| 用途 | 应读取的内容 |
|---|---|
| 核对题量、来源和覆盖 | index.zh.csv 或下载并本地打开 index.html。查看页不联网 |
| 编写读取器 | tasks.jsonl 每题一行，按 a_id 连接其他表。archive 相对仓库根。contract 是现行评分标识，admission 是原准入标识 |
| 核对目标 | requirements.csv 每个 binding 一行，包含历史记录和受控记录。历史项保留 baseline、historical_pass 及缺失字段，不按 pass 单独筛选 |
| 核对参考 | verified_tree 是实测结果树，consulted_tree 是上游对照树。维护修订以实际树和修订号为准 |
| 核对普通行为 | heldout.jsonl 每题一个判据，共 124 个必检子项。A 题核对标准输出，L 题核对普通客户端或非目标套件成员 |
| 切分与复核同源性 | units.csv。group 为正式计分组。source_unit 和 crate_unit 仅作切分，分别为 107 和 104 个单元。默认全量评测 |
| 方法输入 | 只使用 dataset.py export 的单题输出。表、归档、检查器、历史报告和答案不能交给方法端 |

## 在仓库根离线验收

默认入口只需要 Python 3.9 或更高版本的标准库。无需 Git 元数据、Cargo、模型或受控目录。所有命令均不运行题目代码。

```sh
python3 -I -B evaluation/realworld/dataset.py summary
python3 -I -B evaluation/realworld/dataset.py verify --deep
python3 -I -B evaluation/realworld/dataset.py check-split evaluation/realworld/P5.138/folds.csv
python3 -I -B evaluation/execution/repair/test_fr7.py
python3 -I -B evaluation/realworld/rw119/test_delivery.py
```

verify 核对 35 次历史前缀比较、七批回执索引、全部正式归档及源码树、方法输入、切分、留出合同、评分分母和发布表。--deep 加验 P5.127 和 P5.123 的历史快照。SHA256SUMS 中路径相对仓库根。可用 `shasum -a 256 -c evaluation/realworld/P5.139/SHA256SUMS` 单独复核。

提取输入时使用新的仓库外目录。下例只取两道题，省略所有 --id 则导出 119 题。输出仅含按编号隔离的投影 Rust 文件。它们用于生成改动，评测器须将改动还原到原始工程。不能把遮蔽后的投影直接当作构建工程。

```sh
python3 -I -B evaluation/realworld/dataset.py export --out ../fr7-inputs --id A-001 --id L-038
python3 -I -B evaluation/execution/repair/score.py suite
```

新版本只接受完整正式题集。允许分批提交，缺项保留未决，整轮分数留空。prepare、handoff、score 的用法和可信测量约定见 [fr-7](../P5.137/README.md)。复核旧实验时显式指定 --release fr-6 等历史版本。

## 维护端复核

持有既有受控材料时可用 `python3 -B evaluation/realworld/dataset.py verify --deep --controlled ../Miragent-A120-private`。需 tree-sitter 和 tree-sitter-rust 0.23.2 重算遮蔽区间。会核对原端、参考、普通检查及回执摘要，另将 200 项 L 题参考输出和 124 个普通检查子项交给评分解析器核对。回读控制记录不能当作新运行。公开检出无法重建未发布的日志、测试原件和评测环境。

| 阶段 | 变更与证据 |
|---|---|
| [P5.135](../P5.135/) | 归并七期回执，按正式修订校正 A 题七项引用，记录 L-032 辅助回执替代关系，按实测套件重算分类 |
| [P5.136](../P5.136/) | 固定五道特殊题和其余普通检查的非空判据。留出指方法端不可见，不能由此推断上游材料均未公开 |
| [P5.137](../P5.137/) | fr-7 保留原 90 个合同，为 29 个 L 题登记实际修订、可见输入和新语义判据 |
| [P5.138](../P5.138/) | 保留正式组，另立跨组同源与同名库隔离映射，提供可选的五折示例 |
| P5.139 | 固定本目录的全量现行表、离线页、校验和只含方法输入的导出入口 |

## 使用限制

- 参考侧有 223 项使用历史记录、231 项使用受控回执、2 项使用兼容配对。不能将其解释为 456 项在统一环境中重新跑过。原始归档来源表和冻结表仍在 [P5.134](../P5.134/)，历史输入包中是否随附原始入口不等于受控端是否有评测判据。
- 新增旧题 29 道占题量 24.4%，占配置量 43.9%。每题等权，分组宏平均另计。A-108 组含 L-015 和 L-016，总组数按并集计算。
- 旧 62 题余下的 33 个编号含 9 个已覆盖别名、5 个历史排除映射、2 道标准库排除题、1 个旧题别名、16 个受阻关闭项。不得补入分母。
- L-032 的旧辅助回执原件目前不可读，新旧摘要及差异均有保留。它不属于正式目标。P5.127 的 README 和校验器属于原签封，仅说明该历史交接范围。
