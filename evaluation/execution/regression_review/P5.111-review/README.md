# Miragent Real-world · P5.111 复核与交接

**下一项工作是 P5.112，先纠正 7 个构建回执引用。** 本次交接保留 [P5.111 的正式表](../P5.111/formal.jsonl)和[待办表](../P5.111/pending.jsonl)。复核对象为提交 [e6dcc67](https://github.com/jiuxiyan/Miragent-Dataset/commit/e6dcc6708039c6c19682ec666bfec9977ba80a29)。后续阶段尚未在本次交接中执行。

[执行计划](PLAN.md) · [可复制的完整任务提示词](PROMPT.md) · [详细复核报告](evidence/README.md) · [23 题工作表](evidence/worklist-23.zh.csv) · [进度表](../../PROGRESS.md)

## 先读清楚三个数字

- **90 / 110** 是原题通过记录支持的收录量。其中 76 题沿用历史双端结论，9 题采用已有成功回执，5 题采用 P5.110 的新修订。共 84 个隔离组、132 个目标、256 项配置。
- **87 / 110** 是本次建议暂时冻结的范围。从上述 90 题中暂缓 A-029、A-033、A-036 的参考实现定稿。原先的 76 题仍保留独立普通检查复核标记。这个建议没有修改原准入结果。
- **23 题** 是维护工作的优先清单，包括上述 3 题和原待办 20 题。后者由 17 道编译差分候选及 3 道特殊题组成。A-057 已在 17 题内，8 道并发题保留。

原 110 题有 102 个隔离组、166 个目标、315 项配置。维护者记录数据集准入与覆盖范围，未运行真实 Miragent，也没有模型修复率。

## 从仓库根目录开始

用 Python 3.9 或以上版本先核对公开材料。只读核对不编译或执行被测库。

```sh
review=evaluation/execution/regression_review/P5.111-review
python3 -I -B "$review/verify.py"
```

已有授权的受控材料时，再核对 245 份索引内回执、1,438 份输出文件及历史补充证据。以下示例假定受控目录与仓库同级，其他位置可通过参数指定。

```sh
python3 -I -B "$review/evidence/review.py" --repo . --controlled ../Miragent-A120-private
```

只有公开仓库时仍可核实文件、任务分区、补丁版本及纠正表的公开依据。私有回执、隐藏留出和受控测试没有随本次提交上传。未取得受控记录时，不得把文件一致性检查写成本机复跑或已核实的新准入。

## 需要交叉核对的材料

| 任务 | 材料 |
|---|---|
| 复算总量和分组 | [110 题表](evidence/review-110.csv) · [数量与差异](evidence/counts.json) |
| 修正 r0 与 r1 的错链 | [7 项纠正表](evidence/fix-links-7.csv) · [33 项运行与构建关系](evidence/build-links-33.csv) · [P5.107 修订证据](../P5.107/configurations.csv) |
| 区分普通功能与目标结果 | [68 份对照引用](evidence/controls-68.csv) · [40 项独立功能检查](evidence/normal-40.csv) |
| 核对补丁适用范围 | [43 份复建记录](evidence/patches-43.csv) · [历史交接](../P5.108/README.md) |
| 确定后续节奏 | [P5.112–P5.120](PLAN.md) · [34 题原始工作表](../P5.108/queue-34.csv) |

`evidence/` 按原摘要保存本次复核的 12 份材料，含当时的简版建议。接手请使用本目录的 [PROMPT.md](PROMPT.md) 和 [PLAN.md](PLAN.md)。详细说明、脚本和表格均不属于待测模型输入。
