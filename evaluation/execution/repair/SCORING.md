# 用 Miragent 方法记录和受控评测结果计算 FR

在 evaluation/execution 下操作。suite、prepare 和 score 可用 --release 指定同一冻结版。省略时采用最新清单，复核旧轮次请显式指定版本。评分工具只读入已经产生的结果，不运行候选代码。离线校准、真实方法得分和新任务的执行能力分别报告。使用本地隔离环境，保留方法输入、候选和评测输出的物理隔离。外部工作树和只有公开文件的环境不能重建私有证据。

## 默认 fr-7 · 119 题

[完整合同与计分约定](../../realworld/P5.137/README.md) · [语义子项](../../realworld/P5.136/README.md)。下文的历史回执结构对 A 题保持不变。L 题目标额外绑定 recipe，留出项使用 all_of 封装多个必检测量。目标与留出均须来自同一候选树。fr-7 的按题结果另按 A、L 分层，组均值基于正式 111 组。P5.89 的独立读取器只读历史版本。

## 方法端

`python3 -B repair/score.py suite` 导出分母和必过项。方法预算、运行配置和本轮编号应在运行前确定，使用规范 JSON 的 SHA-256 作为 run。每轮保存一个 JSON 对象，键为 schema、suite、run、submissions。前两项等于工具导出值。submissions 是按原编号去重的列表。

- 对每道有返回的题提交 a_id 和 histories。后者是一个列表，每份记录包含 source_file、original_code、original_report、attempts，与 Miragent 的 dataclasses.asdict 输出兼容。直接集成时可将真实 FixHistory 对象交给 method_bridge.consume。每个文件最多交一份历史。按原始投影内容摘要和文件名对齐，支持唯一的内联输入。只接受实际编辑范围内的改动。保持原始文件换行方式。
- 宿主确认超时或无输出时提交 a_id、state、method_receipt。state 只能是 method_timeout 或 no_patch，method_receipt 是宿主记录摘要。不得把缺少结果的题改写为无输出。
- 方法未交补丁、补丁未改动或编辑越界算失败。原始报告称没有异常、原始源码不同或候选状态自相矛盾时，拒绝这份记录，等待纠正。无尝试成功时无补丁。禁止把之后才知道的评测结果用于选择候选。

```sh
python3 -B repair/score.py prepare --histories "$HISTORIES" --out "$REQUEST"
python3 -B repair/score.py score --histories "$HISTORIES" --evaluator "$RESULTS" --pin "$EXPECTED_SHA256" --out "$REPORT"
```

上述路径用绝对路径，输出文件须未创建。prepare 只给受控判分端使用，里面含本轮候选的任务、源码树、检查项和选择摘要所绑定的 trial。没有独立结果时可以省去 --evaluator 与 --pin，核对缺项。控件和参考版不能混入方法提交。

## 评测结果

受控端提供 manifest.json 和按小写 SHA-256 存放的 objects 目录。--pin 取可信评测端另行保存的清单字节摘要，不能采纳方法自己指定的摘要。哈希能校验完整性，不能证明执行者身份。评测端负责保证所记录的程序确已运行、没有绕过检查，并在运行前后记录候选源码树。所用绑定和测量字段由 [score.py](score.py) 严格核对。

清单包含 schema、suite、run、request、observations。request 对 prepare 输出的整个对象计算规范摘要。规范编码为 UTF-8、按键排序、不转义中文、分隔符之间不加空格、无额外换行，见 fr_core.mark。每条观察包含 a_id、task、trial、source、slot、binding、measurement。前六项必须与同一轮检查请求一致。

| measurement 内容 | 判定 |
|---|---|
| state 为 observed，stage 为 build 或 run，engine 为 miri 或 semantic | 核对对应目标或留出项。build 仅用于已确认的编译失败 |
| checks_intact、compiled_tree、after_tree、check_binding | 检查完整，编译时与运行后都是同一候选树，目标与指定检查相符 |
| environment、profile、client、lock、selector | 记录真实环境、配置、客户端、依赖锁和选择标识。目标客户端和选择标识对齐受控索引。留出项按原端环境、配置、客户端、锁核对，selector 使用该检查的 binding |
| code、stdout、stderr、postcondition | 原始进程状态、两条输出流的文件摘要和测试断言结论。空输出用空字节串的摘要。留出标准输出还要和私有预期逐字节核对 |
| 基础设施出错或无法判定 | 只填 state 和 report，后者为实际错误记录的对象摘要。状态见 fr_core.UNRESOLVED |

## 解释结果

真实方法只有同一份候选代码在所有原始目标配置和留出测试都通过时才得 1 分。完整时 rate 等于 fixed 除以 denominator，范围为 0 到 1。group_macro_rate 先算每组修复率，再对各组等权平均。缺题、缺回执或评测设施异常时返回 null，完整列出受影响编号。编译差分和缺少入口的题不进入运行期 FR。

初次 36 题的验收命令是 `python3 -B repair/fr_tests.py`、`python3 -B repair/goal_identity.py` 和 `python3 -B repair/check_suite.py`。后两项需要受控档案。先前通过的 114 题普通功能回归有自己的独立清单。

## 冻结版本与分组

| release | 运行题 | 题组 | 原始目标 | 原始配置 | 有成功对照 |
|---|---:|---:|---:|---:|---:|
| fr-1 | 36 | 34 | 58 | 86 | 36 |
| fr-2 | 53 | 49 | 83 | 152 | 53 |
| fr-3 | 74 | 69 | 106 | 211 | 74 |
| fr-4 | 76 | 71 | 112 | 223 | 76 |
| fr-5 | 107 | 99 | 161 | 305 | 76 |
| fr-6 | 110 | 102 | 166 | 315 | 76 |
| fr-7 | 119 | 111 | 172 | 456 | 119 |

fr-5 是以旧端直接记录为依据的候选评测版。每题只计一次，另有一项独立留出检查。fr-4 是已有原始失败、参考成功和留出验证的子集。fr-5 增补 31 题，具有旧端失败和独立留出，缺少原配置的成功修复样本。上游改变接口、拒绝编译、异常中止或仅在弱化检查后成功，均不能替代候选补丁的成功。使用者应在提交前声明版本，保持方法间分母一致。没有成功样本的题，允许存在尚未证明可解或可能需要接口变更的情况。

fr-5 的结果额外包含 by_calibration。paired 固定为 fr-4 的 76 题，original_only 固定为其余 31 题。只在相应分母完整时计算该部分 FR。全体缺结果不能以部分 FR 代替。不同部分可能共享隔离组，组数按整份清单去重。可信评测端应保存解释器运行跟踪的标准错误流，实际跑过指定入口并验证测试后置条件。空输出、只启动构建、实际执行零个测试的摘要都不能证明运行成功。

本地验收运行 `python3 -B repair/release_check.py --release fr-5`。只检查通用评分逻辑可运行 `python3 -B repair/fr_tests.py` 与 `python3 -B repair/suite_tests.py`。两种测试中的模拟提交不构成真实评测记录。

## 历史全量版 fr-6

显式指定 `--release fr-6` 可重放该版本。运行题 110 道、102 组，166 个原目标共 315 项配置，每题再加一项留出。保留 fr-5 全部 107 题的合同，增加 A-008、A-016、A-046。新增的 3 题另列 archived_summary，原始逐项汇总可以关联已保存的测试和双端项目，但缺少逐次原始运行日志。A-046 还有一项参考端中止。这三题不填补 fr-4 的成功对照数。新补丁仍须提交逐项可信实测，不能提交汇总报告代替。

建议在运行前就记录采用的版本。若只比较正负校准最完整的一组，显式指定 `--release fr-4`。保留有旧端直接观察的样本可指定 `--release fr-5`。需要覆盖已有 110 题则用 `--release fr-6`，一起报告 paired、original_only、archived_summary 三组的分母和分数。全体 FR 由 110 题逐题计分，不能把三个分组的百分比直接平均。编译差分见[单独说明](COMPILE.md)。

受控评测时，最初 36 题的原目标身份在受控的 checks/initial.json，后续分批为 checks/batch-81.json、batch-82.json、batch-83.json、batch-84.json、batch-88.json。按完整 binding 唯一定位，并同时核对 task、a_id、slot、client、profile 和 selector。留出在语义登记表按 P5.75 的版本取原端。严禁把这些登记表、留出、已知修复、候选试验评分或含这些信息的结果包用于方法输入。提交方只接触对应的可见投影和授权输入。

受控复验可用 `python3 -B repair/release_check.py --release fr-6` 和 `python3 -B repair/interface_run.py --methods "$WORKSPACE"`。第二条命令以 3 个本地方法数据类做空格改动测试，不生成模型答案。

## 评测端交接

在受控评测进程里，使用刚刚导入的同一份提交和 prepare 生成的请求。可先做一次只读核验。

```sh
python3 -B repair/handoff.py --release fr-6 --submissions "$HISTORIES" --request "$REQUEST" --out "$HANDOFF_AUDIT"
```

编译轨使用 `--release compile` 和编译轨自己的提交及请求。该命令只保存候选和要求的摘要。Python 交接函数 `handoff.changed_cases(envelope, request, version)` 逐题返回两项。第一项为已核对的原包摘要、候选、检查项与交接身份，第二项为改动过的原包相对路径到还原后文件字节的映射。还原结果只在评测进程内存中使用。其余文件沿用匹配的原包。不要将改动视为可信代码，也不要将它或评测索引传回方法端。

评分工具不启动修复模型或执行提交。只有受控端在现有隔离环境完成实际测量后，才可按上述回执格式计分。如果没有提供候选或受控结果，导出的请求和覆盖核对都不代表已经修复。
