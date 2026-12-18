# 46 题如何接入现有 90 题的格式

[执行计划](PLAN.md) · [逐题安排](queue.zh.csv) · [离线检查脚本](check.py) · [原始准入要求](../P5.127/REQUIREMENTS.md)

## 先看现有文件

原 90 题的详细记录有 6 种历史字段组合。它们共用一份 21 字段准入表和 13 列逐配置表。以 [A-001 在准入表中的行](../frozen90/admitted.jsonl)、[详细记录](../frozen90/formal.jsonl)、[冻结表](../frozen90/freeze.jsonl) 与 [配置表](../frozen90/requirements.csv) 为结构样例，只读取字段和语义，不复制该题取值。保留原始记录的历史差异。L 题统一按已维护的完整记录格式导出。

旧 [L62 输入索引](../../../Miragent-L62/input_manifest.jsonl) 是待办任务卡的集合，含 16 个字段。它不能直接拼到 [A120 的 10 字段索引](../../../Miragent-A120/input_manifest.jsonl) 后面。先取 A120 中已冻结的 90 行，再按下述映射添加实际准入的 L 题。保留 L 编号，禁止改成新 A 编号或覆盖既有目录。

## 起步与续作

以下命令在交接分支的仓库根目录执行，Python 3.9 及以上即可。先查看是否已经有后续阶段。首次开工用第一段，已有阶段按最近一次检验通过的快照续作。已还原的源码可直接核验后使用，无需重复展开。

```sh
git status --short --branch
git rev-parse HEAD
rw=evaluation/realworld
python3 -I -B "$rw/verify.py" --deep
python3 -I -B "$rw/plan46/check.py"
python3 -I -B "$rw/verify.py" --restore ../Miragent-L62-restored
python3 -I -B "$rw/plan46/check.py" --init "$rw/P5.128"
```

`--init` 只创建尚不存在的工作目录，不覆盖进展。继续已存在的阶段直接编辑该目录。举例，完成 P5.128 并进入 P5.129 时，可用以下命令。

```sh
rw=evaluation/realworld
python3 -I -B "$rw/plan46/check.py" --stage "$rw/P5.128"
python3 -I -B "$rw/plan46/check.py" --init "$rw/P5.129" --previous "$rw/P5.128"
# 更新 P5.129 中的表后复核
python3 -I -B "$rw/plan46/check.py" --stage "$rw/P5.129" --previous "$rw/P5.128"
```

初始化只生成起始表，不代表完成该阶段。`--previous` 指向最后一个已核实的阶段。省略时按最初 90 题计算差集。`--init` 接续时只复制六张累计表，受控证据继续按引用保留，不将整套原始日志复制进公开仓库。

## 六张表

所有 JSONL 均为 UTF-8，每行一条 JSON。CSV 维持原列序。冻结 90 的行保留为逐字节不变的前缀。L 题只在新阶段副本中增加或更新，每个已收录编号在前四张表中恰好一行，配置表包含该题全部登记项。未收录的 L 题只进状态表。

| 表 | 内容与核对方式 |
|---|---|
| `input_manifest.jsonl` | 10 字段，沿用 A120 的原版包和项目索引格式。正式 90 的行按编号过滤，新增仅写正式 L 题 |
| `admitted.jsonl` | 21 个顶层字段，按正式题统计目标数、配置数、通过数、修复、功能回归与证据分类 |
| `formal.jsonl` | 新增采用 A-001 的 21 个基本字段，允许保留修订和复验等扩展，原 90 行一律不重排 |
| `freeze.jsonl` | 7 字段，a_id、accepted、contract、flags、in_freeze、reason、source。只写实际冻结的成员 |
| `requirements.csv` | 13 列，一行一项登记配置。每个 binding 唯一。旧 256 行不动 |
| `status.jsonl` | 旧 62 个编号逐一给出去向。初始 9 个别名、5 个排除映射及 2 个标准库排除项固定，剩下 46 行随事实更新 |

### 输入与工程交付

- 从 `Miragent-L62/cases/L-xxx/task.json` 读取 `a_id、case_id、crate、vulnerable_version、source_sha256`。`directory` 为 `cases/L-xxx`，`source_included` 为真。输入归档和解压树在还原后的 `Miragent-L62/cases/L-xxx/source/`。A 题从 Miragent-A120 根定位，L 题从还原的 Miragent-L62 根定位。交给只接受一个根目录的消费者时，在独立输出目录按清单物化 `cases/<a_id>/`，只取正式成员。
- 逐题卡片使用 [原任务卡](../../../Miragent-A120/cases/A-001/task.json) 的 11 个字段。保留 a_id、case_id、crate、vulnerable_version、source_archive、source_tree、source_sha256、source_checksum_verified、harness_status、harness_projects、execution_note。旧题卡扩展字段单独保留在来源索引。路径为题目目录相对路径。
- `harness_project_count、harness_rust_files、harness_status` 描述实际随输入交付的原工程文件。有可随包交付的授权原件时按原格式登记 `recovered_original_files` 和真实正数。若原始工程未随公开输入恢复，沿用 `original_trigger_not_recovered` 和两个 0，另在受控端核对实际评测入口及其指纹。**不能用零值掩盖受控端也没有可用入口的事实。** 原始待绑定状态 `pending_evidence_binding` 不能直接转成正式结论。不得为了公开格式而泄露私有测试、真实触发代码或答案。
- 受控端需要能以编号定位实际评测工程、目标、测试摘要、环境、依赖锁和参考修复。按授权边界隔离维护资料、原版修复输入、评测器与答案。旧交接包中单独存放的上游对照目录不得作为模型输入。

### 新增题的准入记录

1. `a_id、group、contract、package、original_version` 在各表含义一致。`contract` 对应在看修复结果前固定的评测要求。按项目和同源性设置隔离组，不能通过组号改变计分。新增题所有有效目标必须有各自登记配置。
2. 详细记录中 `original_archive` 是原版包 SHA-256，`original_tree` 是对应原始树摘要。`consulted_reference_version、reference_tree` 记录查阅的真实发行对照，无对照时可为 null。`candidate.result_tree` 表示实际验证的修复结果树，两棵树可能不同。
3. 准入表 `repair` 的五项为 kind、origin、files、revision、patch。原样上游发行对照使用 `reference_release`，无独立补丁时 patch 为 null，revision 用准确发行版标识。回移或自写修复用 `maintainer`，给出修订号、补丁摘要和真实变更文件。在详细记录 `candidate` 对应字段中保留同一个修订。不存在发行对照时 `reference_version` 使用实际修订身份，并在 note 说明。不能编造发行版本。
4. `requirements.csv` 保持 a_id、group、contract、binding、client、selector、profile、status、revision、result、old_evidence、candidate_evidence、environment 的顺序。新行 status 为 admitted。result 为 pass 或可回查的 historical_pass。两个证据摘要分别指向独立原版与修复记录。`formal.original_evidence[binding]` 对应 old_evidence，`formal.configurations` 中同一 binding 的 receipt 对应 candidate_evidence。各配置保留 client、selector、profile、result、exit_code 和实际环境关联。历史原件按原来源标注，不伪造成新运行。
5. `goals` 是逐题去重后的 selector 数，`configurations` 是配置行数，`passed` 必须和配置行数相同。`evidence` 下 compat_inline、controlled_receipt、historical_record 三类合计为配置数。`receipts` 如实填可追溯的回执数。普通功能结论、审查记录、原版证据来源等按样例真实填写。不要借用 A-001 的目标、环境、摘要或通过结论。
6. 正式输入的选择器和配置应与受控端事先冻结的要求做集合相等比较。修订、时间、失败原因和重试记录独立保存。通过前复核真实原版证据以及同一参考修复的逐项结果，确认没有只挑成功配置导出的情况。

### 状态表和阶段报告

L-002、L-004 使用锁定状态 `excluded_std`，仅作历史追溯，primary 为 null。它们不进执行队列、阻塞列表或正式集。旧版 verify.py 核对整个 P5.127 历史快照，旧统计不代表本轮范围。以 plan46/check.py 输出的 46 题为准。

`id、case` 不变。其余行的 `status` 为 review、blocked、needs_decision、admitted、duplicate_legacy、same_formal 或 same_excluded。`primary` 仅对别名与排除记录指向主编号，其余为 null。`note` 改填处理事实、限制和下一步。新收录与确认重复的行在 `evidence` 放受控证据包或判重依据的 SHA-256。尚缺依据的行使用 null。`duplicate_legacy` 指向规范 L 编号，不得自指或串接别名。

原版确需纠正时，不覆盖原任务包。在新状态行增加 `source_revision`，含 vulnerable_version、source_sha256、source_tree_sha256、reason、evidence。保留独立纠正包和受控变更依据。跨版本影响可比性必须先决策。校验器核对声明的绑定，不能替你判定两个版本是否等价。

每个完成阶段补一份简短 README，列出新增、恢复、撤回、修订、去重、暂缓和决策项。给出受控复核入口、已做检查、首次新增数、有效旧题累计和正式总数。在新检出中复核交接包及最新阶段，不覆盖前一阶段。检查工具只查表结构、原 90 数据不变、绑定一致性、逐配置关系和集合差，不能独立验证回执真实性、试验是否完整、补丁正确性或最终评分器接入。
