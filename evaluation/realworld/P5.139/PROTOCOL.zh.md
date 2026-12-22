# fr-7 方法历史、评测交接与评分

[运行说明](../README.md) · [合同](suite.json) · [输入遮蔽区间](masks.jsonl) · [逐目标](targets.jsonl) · [L 题执行身份](target_controls.jsonl) · [普通检查](heldout.jsonl)

## 方法输入

每题仅向方法交付导出的 Rust 库文件。遮蔽区间用空格替换，保留原始换行。评测端在内存中恢复受保护字节。请保持文件原有编码与换行。投影不能用作完整构建工程。方法、调参器和检索端不得读仓库、原包、受控客户端、完整测试、候选测量与评测反馈。

运行前固定方法版本、预算、参数、随机种子、检索来源和选择规则。使用 [mark](../rw119/common.py) 的规范 JSON 摘要标识本轮运行，封存历史后才交给评测端。不得按最终评分重选候选。使用公开仓库或原包调优的题及其同源单元需单独披露。

## 历史文件

每轮以 UTF-8 保存一个 JSON 对象，只含以下字段。

| 键 | 内容 |
|---|---|
| schema | 从 suite.json 读取的 miragent-fr-v1 |
| suite | 从同一文件读取的 suite 标识 |
| run | 运行配置的规范摘要 |
| submissions | 按 a_id 去重的提交数组。缺行表示未决 |

每条有返回的提交仅含 a_id 与 histories。每个文件最多一份历史，字段为 source_file、original_code、original_report、attempts。source_file 对应被编辑文件，original_code 必须逐字匹配原投影，original_report.passed 为 false。每次尝试至少提供非空 status 及字符串 fixed_code。按已有顺序取最后一个 status 为 miri_passed 且报告一致的候选，要求该次 miri_report.passed 为 true。冲突会拒收，未通过选择时记作无补丁。该报告只影响候选选择，独立终评仍需逐项测量。

宿主确认超时或无输出时提交 a_id、state、method_receipt。state 只能是 method_timeout 或 no_patch，method_receipt 是宿主记录摘要。缺失记录不得补写为无输出。无改动、越界编辑和无补丁均记失败。具体处理见 [edit_core.py](../rw119/edit_core.py)。

## 交接

从仓库根目录执行。HISTORY、REQUEST、VAULT 使用规范绝对路径。REQUEST 必须是新文件，VAULT 来自可信独立评测端。TRUSTED_DIGEST 为独立保存的 VAULT/manifest.json 原始文件 SHA-256。

```sh
D=evaluation/realworld/dataset_fr7.py
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST"
```

[handoff.changed_cases(envelope, request, 'fr-7')](../rw119/handoff.py) 在可信评测端内存中交接路由和实际修改的文件。普通命令只生成或检查摘要与身份。接收方负责在独立环境中验证受保护内容及检查完整性，实际构建、运行、采集结果。不得在方法端或当前仓库就地执行提交。

## 观察格式

每个评测目录含 manifest.json 与 objects/。非空输出流与报告按小写 SHA-256 命名，空流用空字节串摘要。清单只含 schema、suite、run、request、observations。request 为 prepare 输出完整对象的规范摘要，将对象按键排序，使用紧凑 UTF-8 JSON，保留非 ASCII 字符，无额外换行。拒绝重复键和非有限数。

每条观察只含 a_id、task、trial、source、slot、binding、measurement。前六项必须与同一轮请求一致。每题每槽最多一行，只测量已交付的候选。

| measurement 内容 | 判定 |
|---|---|
| state 为 observed，stage 为 build 或 run，engine 为 miri 或 semantic | 核对对应目标或留出项。build 仅用于已确认的编译失败 |
| checks_intact、compiled_tree、after_tree、check_binding | 检查完整，编译时与运行后都是同一候选树，目标与指定检查相符 |
| environment、profile、client、lock、selector | 记录真实环境、配置、客户端、依赖锁和选择标识。目标客户端和选择标识对齐受控索引。留出项按原端环境、配置、客户端、锁核对，selector 使用该检查的 binding |
| code、stdout、stderr、postcondition | 原始进程状态、两条输出流的文件摘要和测试断言结论。空输出用空字节串的摘要。留出标准输出还要和私有预期逐字节核对 |
| 基础设施出错或无法判定 | 只填 state 和 report，后者为实际错误记录的对象摘要。状态见 fr_core.UNRESOLVED |

## 逐项核对

1. 仍用 miragent-fr-v1 的 histories、请求和观察信封。suite 标识区分不同版本。每条观察绑定 a_id、task、trial、source、slot 和 binding。输出流用对象目录及摘要核对。禁止把控制记录当方法输出。字段校验见 [score.py](../rw119/score.py) 和 [fr7.py](../rw119/fr7.py)。
2. A 题沿用单测量格式。校验已知环境、配置及客户端。历史项没有登记的环境或锁在检查路由中为 null，新的可信测量仍须提供有效的实际摘要。留出结果与已审批的标准输出逐字节比较。
3. L 题的目标测量在同一格式上增加 recipe，取自交接路由。要求实际原端锁、环境、客户端、配置、选择器匹配，并核对结果条数和测试名称多重集摘要。两种早期解释器的日志格式有差异，只有 L-023、L-024 的指定旧档位可按该档位记录与运行标记核对。
4. L 题的 heldout 测量为 `{"state":"all_of","parts":[...]}`。顺序与交接路由的 parts 一致。每一项都用完整测量结构，engine 为 semantic，check_binding 为父绑定，selector 与 recipe 取本子项的路由。任一子项不能判定，整体未决。整项未测或子项未测可用带报告摘要的未决记录。L-038 的排除标记只用于剔除重复的正式目标，余下四项必须齐全。
5. 路由标识只用于核对，不能代替实测。受控端负责实际执行、记录工具链与检查不变性、确认没有额外修改、独立保管摘要。无结果时不要报告修复率。

## 计分

同一候选的所有目标配置与留出项全部通过才记成功。完整时 rate 等于 fixed 除以 denominator。group_macro_rate 先求每组修复率再等权平均，另报 A、L 两层。缺题、缺必测项或评测设施异常时，受影响范围的两项比率均为 null。单独看已测题会改变固定分母。
