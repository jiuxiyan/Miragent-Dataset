# 兼容版 fr-7

[运行说明](../README.md) · [交接协议](PROTOCOL.zh.md) · [离线浏览](index.html) · [逐题表](index.zh.csv) · [机器清单](tasks.jsonl) · [逐配置表](requirements.csv) · [语义规则](heldout.jsonl) · [合同](suite.json) · [切分](units.csv) · [版本](manifest.json)

119 题共 111 个计分组，172 个目标对应 456 个配置绑定。每题另有一个语义槽，共 124 个必检子项，其中 122 个保持项、2 个纠正项。总计 575 个必检槽。A-108、L-015、L-016 共享一个计分组，分层统计会分别计入 A 和 L。

[目标表](targets.jsonl) 中 223 项来自历史记录、231 项来自受控回执、2 项为兼容内联记录。这些来源说明目标的登记依据，实际候选均需重新测量。A 题原合同的 reference 保持历史身份，实际验收树见 tasks.jsonl 的 verified_tree。L 题保留 200 个目标绑定，含 24 项带档位的配置，[执行身份表](target_controls.jsonl) 用于核对环境和测试清单。

[输入遮蔽区间](masks.jsonl) 同时约束两版投影和可编辑范围。[fr-8](../P5.145/) 在相同输入上另行绑定扩展语义要求。
