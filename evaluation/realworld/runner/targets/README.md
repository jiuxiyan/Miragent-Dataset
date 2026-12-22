# Real-world 原有目标检查

[评测说明](../../README.md) · [逐配置表](../../P5.145/requirements.csv) · [目标登记](../../P5.139/targets.jsonl) · [L 系列执行身份](../../P5.139/target_controls.jsonl) · [独立语义检查](../semantic/README.md)

119 题共 172 个目标，展开为 **456 项目标配置**。fr-7 和 fr-8 共用这批配置。公开目录可以直接运行 L-038 的 6 项，其余 118 题的 450 项需要独立评测端提供同一候选的实测回执。缺少任一必测项时，该候选保留未决。新增语义子项与原有目标分别判定。

| 来源 | 题数 | 目标数 | 配置数 | 公开执行范围 |
|---|---:|---:|---:|---|
| A 系列 | 90 | 132 | 256 | 使用独立评测端。历史证据含 223 项历史记录、31 项受控回执和 2 项兼容配对 |
| L 系列外置测试 | 28 | 39 | 194 | 使用独立评测端。每项另有测试数量、名称清单摘要和运行参数摘要 |
| L-038 原包单元测试 | 1 | 1 | 6 | 在候选工程上运行原包的整数格式测试，分别使用 SB、TB 和三个固定种子 |

## 公开执行与验证

[入口](__init__.py)核对每个槽的完整登记。L-038 使用[原包](../../../../Miragent-RealWorld/sources/postscript-0.13.2.crate)和[登记的依赖锁](../semantic/cases/L-038/inherited/Cargo.lock)。评测端在独立目录重建候选，将测试模块与原包逐字节比对，按登记的命令和选项执行。题级普通测试另行排除这个目标，核对剩余四个测试。

[运行代码](cargo.py) 与 L 系列的 34 个继承语义子项共用。运行时禁止联网，核对工具二进制、依赖锁、候选树与测试材料。默认重测保留[环境登记](environments.json)的配置标识，本机实际环境由评测端单独记录。严格模式另核对宿主、SDK、相应的旧版支持文件及跨架构依赖。在兼容环境运行的结果不能证明历史宿主逐字节复建。

在仓库根执行下列离线检查。它核对两版目标集合、原包测试和配置摘要，确认错配的登记被拒绝，外置项在两版解析器中均保持未测。离线检查不构建或运行候选。

~~~sh
python3 -I -B evaluation/realworld/runner/targets/test_targets.py
~~~

## 独立评测端交付

当前公开版的[合并入口](../evaluate.py)接收同一份 fr-8 请求的目标测量。评测端在方法完成并封存候选选择后，使用[交接协议](../../P5.145/PROTOCOL.zh.md)取得任务、试验、候选树和槽身份。请通过独立可信渠道提供目标目录及其 `manifest.json` 原始字节的 SHA-256。交接时分别使用 `--targets` 和 `--targets-pin`。全量受控评测另可直接交给对应版本的评分入口。

| 对象 | 必须核对的内容 |
|---|---|
| `manifest.json` | 仅含 `schema`、`suite`、`run`、`request`、`observations`。请求摘要基于完整 prepare 对象的规范 JSON |
| 目标记录 | 仅含 `a_id`、`task`、`trial`、`source`、`slot`、`binding`、`measurement`。每个已交付候选的同一槽最多一条。目标目录不能含 `heldout` |
| 已测状态 | `state=observed`、`engine=miri`、`stage=run` 或可归因的 `build`。核对 `checks_intact`、`compiled_tree`、`after_tree` 和 `check_binding` |
| 测试身份 | 核对 `profile`、`environment`、`client`、`selector`、`lock`。A 系列中未预设的环境或锁仍需传入实际摘要。L 系列还要核对 `recipe`，成功时核对实际测试数量与名称多重集 |
| 进程与对象 | 记录 `code`、`stdout`、`stderr`、`postcondition`。非空原始字节按小写 SHA-256 存入 `objects/<摘要>`。空流使用空字节串摘要 |
| 未测或未决 | 只含 `state` 和非空报告的 `report` 摘要。缺少独立回执时，合并入口记录缺项，单独调用本模块返回 `not_run`。两种情况均不计通过 |

评分器逐项复核[原目标身份](../../rw119/fr7.py)与[原始输出](../../rw119/score.py)。目标回执不能跨请求、跨候选或跨版本复用。历史对照、单元测试与语义检查的通过数均不能填入未测目标。
