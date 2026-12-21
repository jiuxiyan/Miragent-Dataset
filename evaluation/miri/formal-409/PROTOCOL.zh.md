# Miri 409 题评分协议 v2

[进度与覆盖边界](../review-409/PROGRESS.md) · [版本清单](../review-409/versions.json) · [回归矩阵](../review-409/GATES.md) · [旧版协议](https://github.com/jiuxiyan/Miragent-Dataset/blob/c7b1a7a348efc7179a5ef7d71c1a260403c2d89c/evaluation/miri/formal-409/PROTOCOL.zh.md)

## 角色和交接

方法端只读独立导出，包含去注释题目、必要模块、可见约束、许可和清单。每题只能提交入口全文。保留真实的目录深度和只读辅助材料。评分端读取信封以重算提交摘要，离线判定，不执行候选。信封、请求和存储都留在受控侧。

正式试验先冻结方法版本、选择规则、检索与反馈范围、可见输入及最终提交，再接触私有材料。方法版本和选择规则随信封的 method.version、method.policy 提交为非空字符串。信封 schema 为 miragent-miri-409-histories/2，另含 suite、run 和 submissions。每条提交含 id、state、source、selection。selection 是非空对象，记录可复核的选择过程或凭证。只有 delivered 携带 UTF-8 源文件，no_patch 和 method_timeout 的 source 为 null。缺交不填行。同一输入组可见材料一致时共享选择和提交，独立测量每个题号。

~~~sh
E=evaluation/miri/dataset_409.py
python3 -I -B "$E" summary
python3 -I -B "$E" export --out "$INPUTS"
python3 -I -B "$E" prepare --histories "$H" --out "$REQ"
python3 -I -B "$E" handoff --histories "$H" --request "$REQ" --inputs "$INPUTS" --out "$BUNDLE"
python3 -I -B "$MIRI_VAULT/formal-409/tools/f409.py" measure --request "$BUNDLE/request.json" --candidates "$BUNDLE/candidates" --store "$TAG"
python3 -I -B "$E" score --histories "$H" --evaluator "$MIRI_VAULT/formal-409/stores/$TAG" --pin "$PIN" --out "$REPORT"
~~~

输出位置和 TAG 每次新建。交接从信封重算请求，只交选择、方法与源码的摘要、任务绑定和必要可见约束，源码按题号和真实相对路径随交接树提供。交接时使用 --inputs 可核查实际导出；不指定时由冻结的公开材料重建。历史和候选选择明细不进入请求。PIN 必须来自本次可信测量端的交付记录，与待验存储分开保存，评分时禁止从待验文件自行计算信任根。

正式套件使用 summary 的 formal 标识。独立校准使用 calibration 标识，prepare、handoff、score 三步均须加 --calibration。两者的任务集合、配置和分母相同，标识不同。旧信封、旧测量或跨用途混用均拒收。即使旧材料有正式通过记录，v2 正式评分也要求 [admission.json](../review-409/admission.json) 含有当前版本和契约的准入证据。

## 判定顺序

1. **身份和结构。** 校验可信存储摘要、套件、方法及选择、请求、提交、版本和逐行语义绑定。每项执行清单固定配置、revision、参数顺序、平台、客户端、运行器、测试及观察标识、归属和重复数。先按候选和隐藏模块独立装配预期构建，再复核实际编译文件、辅助树和命令。回执绑定执行实例、试验和重复序号。允许两次输出相同。禁止复用同一执行。身份冲突、目标键缺失或额外、外来或重复测试、过期版本会使整份存储退出非零，不输出部分成绩。
2. **完整性。** 运行均需禁网。正式测量的每项官方目标和继承配置各一次，保持项各三次。对登记的实际入口和行为配置分别检查一次和三次。校验测试顺序、逐项状态、汇总、退出码、观察前缀和归属。无正常汇总的提前终止、漏项、忽略、过滤、重复不足、禁网不满足或无法归因保持单题未决。两种测试运行器使用相同规则。本版不为没有完整测试证据的提前终止开设行为偏差例外。编译器和 Miri 的明确诊断另按终止原因处理。
3. **判定候选。** 全部官方目标和题级语义检查合取。编译拒绝、目标非正常退出、语义路径的 Miri 诊断、入口违规和可归因的行为偏差分开。明确的缺测由评测端生成带非空脱敏说明的未决记录。invalid_measurement、infra_error 和 evaluator_timeout 保留原原因。未交付或没有测量记 not_run。尚无新版准入的交付结果记 not_admitted，存在更具体未决原因时优先保留。
4. **汇总。** 缺交不移出分母。no_patch 与 method_timeout 分列为失败。同一题任一检查未决时全题未决。总题率为通过题数除以 409。组宏平均先对各组内题目取平均，再对 408 组等权取平均。任一未决使两项总比率均为空，分层只看本层完整性。两项率均指当前用途，校准数字不能用作模型实验成绩。

## 复建与隔离

受控目录和旧套件须分别配置，详见[复建说明](../review-409/REPRODUCE.md)。版本摘要覆盖公开评分、入口、生成器、受控工具、参数、契约和环境。判据变化后重新判分，影响运行则重新实测。r1 和 sealed 各有三次正端校准，rebuild 使用独立进程和新目录，至少一次正端并反序重放替换。替换检出只证明比较逻辑，真实偏差需另有通过全部目标及入口执行的提交，在指定行为断言失败。

隔离检查范围见 [isolation.json](../review-409/isolation.json)。扫描本次 Miri 发布目录、代码、入口说明和方法导出，排除扫描记录和校验和自身。去注释源与冻结文件逐字比对后单列上游重合。扫描无法证明模型训练集、未来检索或其他仓库没有接触题目。完整受控环境和私有材料不随公开 Git 提供。
