# Miragent A120 · 数据与正常回归 v1.0

**正式收录 114/120 题，105 个隔离组。** 这些题都有可核的原始入口、成对发行包、实际客户端以及按选定配置在两端成功复跑的记录。113 题有原工程。A-045 只有经核对的构建器材料。6 题缺少非空入口，未收录。

[离线查看 120 题](P5.72/index.html) · [中文表](releases/v1.0/status.zh.csv) · [114 条完整记录](releases/v1.0/admitted.jsonl) · [正常回归清单](releases/v1.0/normal.csv) · [4 题内部技术清单](releases/v1.0/internal_technical.csv) · [6 题缺件表](releases/v1.0/hold.csv)

## 先选对数据

| 用途 | 选取方式 | 可得到的结果 |
|---|---|---|
| 正式数据、软件包兼容性、正常行为回归 | 读取 admitted.jsonl 内的 normal 或 normal.csv | 110 道运行题和 4 道编译题，共 114 份不同客户端。每题旧版与参考版各有一份消费端回执 |
| 历史材料优先复核 | 按四类材料均大于零筛选 | 53 题同时有历史运行日志、诊断、功能测试和修复端记录，尚需核对同配置目标与单题改动 |
| 内部修复评测准备 | 仅用 internal_technical.csv 的 4 题 | A-119、A-075、A-082、A-078 共 15 项已核技术检查，限已有编译配置 |
| 独立评测 | 沿用原有独立流程 | 批准 0 题，未运行修复方法，修复率无定义 |

本版适用于内部数据分析和正常使用回归。组用途未知。未放行任何模型输入。不得把正常用法通过率用作修复率，也不能据此宣称独立盲测、漏洞复现或真实用户使用。登记和验收均由本地程序完成。发生分组抽样或划分时要使同一 isolation_group 保持在一起。

## 离线使用

在解压目录或仓库的 evaluation/execution/realworld 下运行。读取器使用 Python 3.9 及以上的标准库。直接用浏览器打开 P5.72/index.html 可搜索、跳转同组题及导出筛选结果。页面显示冻结时的状态，不读取用户的本地问题日志。

```sh
python3 -I -B dataset.py verify
python3 -I -B dataset.py show A-093
python3 -I -B dataset.py list --group A-061
python3 -I -B dataset.py list --technical
python3 -I -B dataset.py list --complete-history
python3 -I -B dataset.py compare releases/v1.0/acceptance.csv
python3 -I -B dataset.py export local.sqlite
python3 -I -B dataset.py export --track runtime runtime.jsonl
python3 -I -B test_release.py
```

导出仅写新文件。便携包已提供只读使用的 miragent.sqlite。按需生成自己的副本。命令 compare 对照运行回执和选定配置，逐题统计正常输出匹配。缺端点、依赖失败、执行受阻、超时和输出差异单独记录。重复端点、跨题输入及错误环境直接拒绝。数字摘要证明文件一致性，未提供独立身份认证。

```sql
SELECT profile, count(*) AS cases
FROM normal_regression GROUP BY profile ORDER BY cases DESC;

SELECT a_id, crate, old_version, reference_version, observation
FROM internal_technical ORDER BY a_id;

SELECT a_id, crate, isolation_group
FROM four_historical_roles ORDER BY isolation_group, a_id;
```

## 字段与证据

- 每行一个原编号。a_id 为主键，case_id 保留原记录身份，isolation_group 约束分组。112 对不同发行包对应 114 题，两组同包题分别保留独立入口和控制。详见 [groups.csv](releases/v1.0/groups.csv)。
- endpoints 与 primary 记录**首轮**结果。normal.endpoints 与 normal.profile 记录**实际通过**的版本、依赖锁、环境和验收摘要。主配置构建受阻 11 题，均有补充配置。5 题需对参考端适配公开接口。16 题只测了有限操作。17 题存在其他历史行为争议。以上集合可重叠。
- normal.observation 为此次普通客户端的观察目的。normal.expected_native 用于再次运行的原生输出比较。107 题直接匹配，另 7 题历史解释器输出存在单独验证过的固定前缀。仅在历史与原生比较时标注该差异，新消费端输出均按完整原生字节比较。
- materials 以题内非空摘要去重。日志、诊断、功能测试或修复端证据的存在不能说明特定输入已执行。历史使用线索放在 risks。review_files 是已具备的受控审阅副本文件数。model_release 全部为 withheld。
- [过程反馈](releases/v1.0/attempts.csv)共 336 端，包含失败。[处置对照](releases/v1.0/feedback.csv)保留差异和实际通过配置的关联。[生效配置](releases/v1.0/endpoints.csv)和[消费端回执](releases/v1.0/acceptance.csv)各有 228 端，按 a_id 和 side 连接。重复观测不增加题数。
- row_sha256 固定首轮记录，frozen_sha256 同时固定生效配置、材料与验收结果。CURRENT.json 绑定发布清单。版本、历史文件及原件保持不变。便携包不含源码、私有客户端、原始诊断、历史故障程序或答案。受控复跑需要原有本地材料和对应工具链。

## 记录问题与撤回

本地反馈使用单独的 JSONL 文件。以下操作使用示例事件日志，请勿把演练并入实际运行记录。

```sh
python3 -I -B dataset.py --events demo.jsonl report A-078 exposure
python3 -I -B dataset.py --events demo.jsonl verify
python3 -I -B dataset.py --events demo.jsonl export after-hold.sqlite
```

首次 report 创建日志。应保留返回的 event.id。确认原问题已解决后，使用 `python3 -I -B dataset.py --events demo.jsonl resolve 报告摘要` 显式解除。每次查询、复跑或导出都要传入同一个日志。省略日志时读取原始冻结版。写入使用 macOS 或 Linux 的文件锁。

- source_mismatch、receipt_mismatch、wrong_pair 暂停本题。exposure、duplicate 暂停整个隔离组。A-078 的示例会同时暂停 A-061、A-078、A-094。
- build_issue、behavior_question、scope_limit 记录待核反馈，保留已通过的数据。多项问题要逐个解决。日志按摘要连接并绑定本次发布。请自行留存日志及最后的 head，单份日志无法证明末尾未被删除。
- 如果原件、客户端或判断发生变化，应另建订正版并重新进行相应实测。不要编辑冻结文件伪造一次解除。
