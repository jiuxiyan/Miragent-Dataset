# fr-8 受控交接与证据格式

[运行说明](../README.md) · [离线入口](../dataset_fr8.py) · [注册表](../rw119/semantic/release.py) · [评分](../rw119/semantic/scoring.py) · [历史验收摘要](acceptance.json) · [回归测试](../rw119/semantic/test_release.py)

## 版本与隔离

本版本为默认评分协议。下列离线命令不运行模型、编译器、解释器或提交的代码。实测见[公开运行器](../runner/README.md)。始终从仓库根调用。检查原协议用 [fr-7](../P5.139/PROTOCOL.zh.md) 和 [P5.139](../P5.139/README.md) 的命令。默认入口为 fr-8。

1. 锁定方法版本、参数、随机种子、可读材料、检索库、反馈渠道、缓存和候选选择规则。方法只接收按题导出的源码。不得共享仓库、客户端、参考答案、日志、控制记录或下面的请求及结果。选定候选并封存其历史后才开启终评。
2. [输入投影](../P5.139/masks.jsonl)、允许编辑的位置、原树和目标配置保持不变。119 题全部登记，不支持私自删题再计算分数。按题间切分训练或调参时用 [严格单元](units.csv)，同一单元的题不得跨集合。全量回归结果与未参与调优的留出结果分别报告。
3. 评测端只把独立的构建与测试环境用于测量。终评后不将细项、总体分数或错误信息回流到同轮重试、搜索、调参或候选选择。如果发生回流，将有关题及其同源单元单列，不能继续称为本轮盲评。

## 调用

下面的路径变量均在评测端设为绝对路径。out 文件必须尚不存在。prepare 和 score 共用同一份已锁定的历史文件。handoff 校验实际变更可复原且与请求相同，终端只会收到数量、标识和摘要。

~~~sh
D=evaluation/realworld/dataset.py
python3 -I -B "$D" suite
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST"
~~~

- 历史信封沿用 miragent-fr-v1 的 schema、suite、run、submissions 四个字段。suite 必须使用 [suite.json](suite.json) 内的 fr-8 标识。重复键、未知题号、用户自报测试结论、跨版本记录均不受信。单条提交沿用原始 histories 或已凭证化的 no_patch、method_timeout。使用原协议封存的选择逻辑和输入遮蔽，重新绑定新版合同及试验编号。旧版的测量清单不能直接导入。
- 从外部可信渠道取得评测端 manifest.json 全文件 SHA-256，作为 TRUSTED_DIGEST。摘要证明给定字节一致，不自动证明评测端可信。没有外部测量时同时省略 evaluator 和 pin，只能查看交付状态与未决范围。
- 可信评测器可在内存中调用 `Round(envelope).changed_cases(request)` 取得配方和改动字节。改动仍为不可信内容。普通命令不写出候选树。每题 checks 包含所有目标与一个 heldout。后者的 inherited 保留原始配方，supplements 依次传递新增项的客户端和构建身份，不带期望和原始输出。

## 测量

评测存储由 manifest.json 与按 SHA-256 寻址的 objects 目录组成。空字节流直接用其 SHA-256，其他流使用原字节文件。所有文件路径须规范且不重定向。清单严格包含 schema、suite、run、request、observations。request 为 prepare 完整对象的规范摘要。规范摘要将对象按键排序，使用紧凑 UTF-8 JSON，不转义非 ASCII 字符，不允许重复键及非有限数，不含结尾换行。

每个观测严格包含 a_id、task、trial、source、slot、binding、measurement。每题每槽最多一行，身份必须与 prepare 逐项匹配。评测要记录实际编译和测试的候选树。没有补丁的题不能提交测量。

| 范围 | measurement |
|---|---|
| 目标 | 全部沿用 [fr-7 的原目标解析器](../rw119/score.py) 与 [配置核对](../rw119/fr7.py)。固定 binding、slot、客户端、选择器和适用档位 |
| 题级语义 | 恰含 state、inherited、supplements，state 为 all_of。inherited 是旧测量对象，supplements 是按 [heldout.jsonl](heldout.jsonl) 顺序给出的列表。数量和顺序必须相符 |
| 继承部分 | A 题沿用单一测量，L 题沿用 state 为 all_of 的 parts，按原有顺序逐项核实。check_binding 和选择器使用旧协议的标识 |
| 新增部分 | 每个元素含下表全部字段。check_binding 为对应完整 supplements 元素的规范摘要。不能使用外层 heldout 或相邻子项的摘要 |
| 未决 | 整槽或继承测量可用 state 与 report。单个新增子项未决再带 check_binding。state 可取 not_run、infra_error、evaluator_timeout、invalid_measurement、unresolved，report 为可读的非空报告摘要 |

| 新增测量字段 | 验收要求 |
|---|---|
| state、stage、engine | observed、build 或 run、semantic |
| compiled_tree、after_tree、checks_intact | 前两项均为封存的候选树标识，最后一项须为布尔真 |
| client、profile、environment、manifest、lock、registry、build、arguments、check_binding | 与对应路由逐项一致。编译清单、锁、工具链、依赖集合与构建选项按原版确定。运行参数固定为空，禁止将校准用的替换模式作为方法测量 |
| code、stdout、stderr、postcondition | 进程退出码为 0 到 255 的整数，两路流分别回读，后置条件为布尔值 |

新增项检查有序、非空且数量完整的测量，正常退出还要核对期望摘要与后置条件。可归因的行为差异、构建拒绝、程序异常、后置条件失败按相应失败处理。环境不支持、超时、空观察、截断记录或无法归因的部分证据不判通过。配置错配、重复、缺少必填字段及冒用其他候选会拒收整份测量。完整槽中有未决子项时整槽未决。缺少整个必测槽的题保留未决。

## 计分与复核

只有全部目标及语义子项通过才给该题记一次成功。无补丁沿用原协议的失败记法。未决优先于已知的局部失败，存在未决时相应范围的 rate 和 group_macro_rate 为空。整体保持 119 题与 111 组，另报 A 和 L。评分器内部复用原分组、缺测与选择逻辑，先验证全部新增证据再把合取结果送入原题级判定。输出使用 fr-8 的套件、请求和试验标识。

[历史受控回读](acceptance.json)曾将参考端归档输出送入候选侧解析器，另行核实每个原端和参考端身份。当前公开版只复核摘要与回归测试。14 道维护修订使用 P5.123 实测修订的普通输出。解析演练无候选试验，不产生方法成绩。两个版本若需比较，须基于同一批封存候选分别取得各自完整测量和可信摘要。撤回时选择原入口与原信封，禁止复制或重新标记 fr-8 证据为 fr-7。
