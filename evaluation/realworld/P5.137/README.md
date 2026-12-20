# fr-7 · 119 题统一评分

[正式合同](suite.json) · [版本对应](contracts.jsonl) · [输入遮蔽区间](masks.jsonl) · [逐目标](../P5.135/targets.jsonl) · [L 题执行身份](target_controls.jsonl) · [普通检查](../P5.136/heldout.jsonl) · [格式说明](../../execution/repair/SCORING.md)

默认清单的 SHA-256 套件标识为 `c65411c18cc1244f0e1f1579956f54ea934a421b0d13b116e96801d185624ff0`。按 119 题计分，分属 111 个组。172 个目标对应 456 个必过绑定，另有逐题语义绑定 119 个，共 575 项。每题只计一次。A、L 分别给出分母和结果，按正式组做组均值。任何未决项都会令相应范围的修复率为 null。归档控制不是方法得分。

## 版本与输入

- A 题保留全部 90 个 fr-6 合同及输入边界。为保持旧身份，其 reference 字段仍表示查阅过的发行树。实际准入修订见 contracts.jsonl 的 verified_tree。原版使用 old。
- L 题保留 29 个编号和 200 个原目标绑定，换用实测结果树、隔离后的输入摘要及新留出合同。旧合同与新合同一一对应。只接受套件中精确登记的 L 合同，包括带 @ 档位的 24 项配置。没有上游对照时不虚构版本。
- 方法端只读从原版包按 masks.jsonl 重建的投影。只交付允许的 Rust 库文件，遮蔽区域替换为空格，保持换行。已有 A 题与历史受控投影摘要相同。L 题排除测试文件、测试区块、注释及线索。修改只能落在原样可见的可编辑行，评测端在内存恢复保护字节。投影不作为可编译工程。
- 公开检查和默认评分只需 Python 3.9+ 标准库。维护端从原件重算遮蔽区间另需 tree-sitter 与 tree-sitter-rust 0.23.2。历史私有接口保留原有依赖。

## 只读消费

在仓库根执行。suite 不调用任何模型、构建器或评测器。fr-1 到 fr-6 可通过 --release 指定。

```sh
python3 -I -B evaluation/execution/repair/score.py suite
python3 -I -B evaluation/execution/repair/release_check.py
python3 -I -B evaluation/execution/repair/test_fr7.py
```

已有一次真实试验的输入时，按 [方法端约定](../../execution/repair/SCORING.md#方法端) 交给 prepare。使用绝对路径，输出路径须尚不存在。handoff 仅验证请求、边界和绑定，不导出测试或运行代码。

```sh
python3 -I -B evaluation/execution/repair/score.py prepare --histories "$HISTORIES" --out "$REQUEST"
python3 -I -B evaluation/execution/repair/handoff.py --submissions "$HISTORIES" --request "$REQUEST"
python3 -I -B evaluation/execution/repair/score.py score --histories "$HISTORIES" --evaluator "$RESULTS" --pin "$EXPECTED_SHA256"
```

评测端独立保管 manifest.json 的字节摘要。提交方不能自行指定可信证据。内存交接入口为 handoff.changed_cases。只在可信评测端使用，变更内容按未信任输入处理。候选树必须与回执的编译树、运行后树完全相同。

## 测量接口

1. 仍用 miragent-fr-v1 的 histories、请求和观察信封。suite 标识区分不同版本。每条观察绑定 a_id、task、trial、source、slot 和 binding。输出流用对象目录及摘要核对。禁止把控制记录当方法输出。字段校验见 [score.py](../../execution/repair/score.py) 和 [fr7.py](../../execution/repair/fr7.py)。
2. A 题沿用单测量格式。校验已知环境、配置及客户端。历史项没有登记的环境或锁在检查路由中为 null，新的可信测量仍须提供有效的实际摘要。留出结果与已审批的标准输出逐字节比较。
3. L 题的目标测量在同一格式上增加 recipe，取自交接路由。要求实际原端锁、环境、客户端、配置、选择器匹配，并核对结果条数和测试名称多重集摘要。两种早期解释器的日志格式有差异，只有 L-023、L-024 的指定旧档位可按该档位记录与运行标记核对。
4. L 题的 heldout 测量为 `{"state":"all_of","parts":[...]}`。顺序与交接路由的 parts 一致。每一项都用完整测量结构，engine 为 semantic，check_binding 为父绑定，selector 与 recipe 取本子项的路由。任一子项不能判定，整体未决。整项未测或子项未测可用带报告摘要的未决记录。L-038 的排除标记只用于剔除重复的正式目标，余下四项必须齐全。
5. 路由标识只用于核对，不能代替实测。受控端负责实际执行、记录工具链与检查不变性、确认没有额外修改、独立保管摘要。无结果时不要报告修复率。

受控检查读回全部 200 项 L 题参考输出与 124 个普通检查子项，通过本版解析器对照，不生成试验历史。A 题历史目标仍按原档案核对，不补造完整测量。
