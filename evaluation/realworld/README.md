# Miragent Real-world 119

公开版包含 119 道正式题，覆盖 106 个 crate、111 个计分组和 172 个目标。两版共用 456 项目标配置与 119 个题级语义槽。每题所有必检项都通过才记成功。方法修复率需要真实提交及独立测量，公开验收和合成回归均不产生方法成绩。

| 入口 | 冻结表 | 保持项 | 纠正项 | 语义子项总数 |
|---|---|---:|---:|---:|
| [dataset.py](dataset.py) 或 [dataset_fr8.py](dataset_fr8.py) 默认 fr-8 | [P5.145](P5.145/) | 248 | 3 | 251 |
| [dataset_fr7.py](dataset_fr7.py) 显式 fr-7 | [P5.139](P5.139/) | 122 | 2 | 124 |

**[本地安装与实测](runner/README.md)**　公开版带有[全部 251 项语义测试](runner/semantic/)，可使用原包校准，或在还原后的候选树上运行。完整修复率还要检查 456 项目标配置。当前 L-038 的 6 项随原包提供，其他 450 项由独立评测端交付[同一请求的回执](runner/targets/)。缺测时仍可查看单独的语义报告。

## 复核公开版

从仓库根目录运行，使用 Python 3.9 及以上版本的标准库。下列命令无需联网，不运行模型、Rust 编译器、Miri 或候选代码。

```sh
D=evaluation/realworld/dataset.py
E=evaluation/realworld/dataset_fr7.py
shasum -a 256 -c evaluation/realworld/SHA256SUMS
python3 -I -B "$D" summary
python3 -I -B "$D" verify --deep
python3 -I -B "$E" verify --deep
python3 -I -B "$D" check-split evaluation/realworld/folds.csv
```

- [SHA256SUMS](SHA256SUMS) 的路径以仓库根为基准，覆盖本目录和两个兼容脚本。请从已核实的提交获取摘要清单。
- 两个入口的 `verify` 都检查两套冻结表、两份原表的可逆路径迁移、任务合同、目标绑定、切分和目录清单。还会核对 [111 份原始源码归档](../../Miragent-RealWorld/sources/) 的摘要与源码树，再按冻结的字节区间重新投影，与 [2,901 份方法输入](../../Miragent-RealWorld/inputs/) 逐文件比较。返回的计数按所选版本展示。
- `--deep` 另跑六组公开离线回归，包括投影及切分反例、两版全部 119 题的合成编辑与交接、历史命令行输出摘要比对以及 952 种合成判定。测试中模拟的编辑、解析状态和缺测均不代表真实方法表现。
- `suite` 输出本版完整合同，`summary` 输出版本与规模。两者可带 `--out` 写入新的绝对路径文件。公开摘要中的 `controlled`、`historical_verifiers` 为 false，详见下方历史核验范围。

## 导出方法输入

```sh
python3 -I -B "$D" export --out ../rw-example --id A-001
python3 -I -B "$D" export --out ../rw-all
```

输出目录必须位于仓库外，父目录已存在，目标目录尚未创建。`--id` 可重复，省略时导出全部 119 题。两版导出完全相同。每题仅含脱敏 Rust 文件，评测端保留原包及受保护字节。分发原始或投影材料前请核对[来源与许可](../../Miragent-RealWorld/NOTICES.md)。

盲评时只把当前题的导出目录交给方法。隔离评测仓库、原包、其他题、检查表、检索缓存、测量环境、日志及候选反馈，记录方法和检索库版本以及可能的预先接触。公开输入可能与既有开源代码重合，切分检查无法排除预训练污染。

## 题间切分

[默认五折](folds.csv) 每折 23 或 24 题。全量计分固定为 119 题，A 系列 90 题、L 系列 29 题。111 个正式计分组与切分单元分别统计。

- 传入含且仅含 `a_id,split` 两列的 CSV，每题一行，标签非空。默认 `--policy crate` 将同组、同原包、同原树、同投影、同结果树或同 crate 的题按传递闭包合并为 104 个单元。
- `--policy source` 省去 crate 名合并，得到 107 个单元。同一单元跨集合会被拒绝。按题训练或调参时优先使用严格的 crate 切分，留出结果与全量回归分列。

## 接收提交与独立测量

[fr-7 交接协议](P5.139/PROTOCOL.zh.md) 说明输入历史、选择逻辑与评测对象格式。[fr-8 交接协议](P5.145/PROTOCOL.zh.md) 说明新增的约束、测量字段和版本隔离。每轮选定同一入口，使用对应的 suite。不同版本的请求、候选标识和测量清单不可互换。

以下变量均由评测端提供。HISTORY 为已封存的历史 JSON 绝对路径，REQUEST 和 REPORT 是尚不存在的绝对路径文件。VAULT 指向独立评测目录，TRUSTED_DIGEST 为从可信渠道取得的 manifest.json 原始字节 SHA-256。

```sh
D=evaluation/realworld/dataset.py
python3 -I -B "$D" suite
python3 -I -B "$D" prepare --histories "$HISTORY" --out "$REQUEST"
python3 -I -B "$D" handoff --submissions "$HISTORY" --request "$REQUEST"
python3 -I -B "$D" score --histories "$HISTORY"
python3 -I -B "$D" score --histories "$HISTORY" --evaluator "$VAULT" --pin "$TRUSTED_DIGEST" --out "$REPORT"
```

`prepare` 封装候选请求，`handoff` 在内存中恢复编辑并核对摘要，二者均不执行提交。独立评测端负责实际运行并保存原始测量。省略 `--evaluator` 和 `--pin` 时可查看交付与未决情况。方法明确无补丁记失败，缺题、缺测、评测设施故障保留未决。受未决影响的 `rate` 和 `group_macro_rate` 为 null。摘要只能证明所读字节与指定摘要相符，评测端身份需要独立建立信任。

兼容命令行 [score.py](../execution/repair/score.py) 和 [handoff.py](../execution/repair/handoff.py) 同样默认使用 fr-8。需要 fr-7 时请显式传入 `--release fr-7` 或改用 [dataset_fr7.py](dataset_fr7.py)。旧 Python 模块仍提供 fr-7 的底层解析器，供 fr-8 继承检查使用。

## 历史核验范围

[冻结摘要](rw119/pins.py) 对应 [58efa1a 的原发布内容](https://github.com/jiuxiyan/Miragent-Dataset/tree/58efa1aafea21570a6847677a7b57bb3607e54f1/evaluation/realworld)。两份 tasks.jsonl 仅将 archive 路径改为统一的 Miragent-RealWorld/sources/。核验时会在内存恢复旧路径并比对完整原表摘要。两版 suite、requirements、heldout、units 和 CSV 评审表保持原始字节。fr-8 离线浏览页仅更新了默认版本说明。

[fr-8 历史验收摘要](P5.145/acceptance.json) 记录原受控环境的结果。当前仓库已包含语义测试源码和新环境构建脚本，历史受控日志、参考修复和原始评测环境独立保存。历史建库、旧版验证器及 `verify --deep --controlled` 需独立检出上述原提交并配备原受控材料。请勿把历史回读或当前公开验收当作新方法实测。
