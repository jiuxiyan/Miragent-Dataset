# Miri 正式评测

本版固定为 **407 题、406 个输入组**。评分时每题都须通过它的全部官方配置和语义检查。合计 455 项官方配置和 407 项语义要求，可在 [requirements.csv](requirements.csv) 中逐项核对。题目结构、输入许可与平台见 [Miri Dataset](../../Miragent-Miri/)。

## 运行评测

使用 [runner/](runner/) 本地构建并实测候选。公开内容包括 [逐题测试](runner/fixtures/)、[观测规则](runner/rules/)、[执行计划](runner/probes.jsonl)和[观测器构建材料](runner/observer/)。[运行说明](runner/README.md)给出了从新克隆开始的完整步骤。公开运行器使用独立的运行环境和报告标识，保留题集、评分规则以及分母。

## 获取输入

从仓库根目录运行。离线核验和导出只需 Python 3.9 或更新版本的标准库。使用仓库外的新目录，文件路径请避开符号链接。

```sh
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
CLI=evaluation/miri/dataset.py
python3 -I -B "$CLI" verify --deep
python3 -I -B "$CLI" summary
python3 -I -B "$CLI" export --out "$WORK/inputs"
```

`verify` 复算清单、源码、可见入口、配置与逐题验收记录的关联并核对 [SHA256SUMS](SHA256SUMS)。`--deep` 另运行评分和交接回归测试。`export` 支持重复使用 `--id` 选择部分题。只允许待测方法读取导出的输入，不要把评测工具、上游文件或仓库历史挂载给方法端。

## 提交格式

组织者将方法输出汇编为 UTF-8 JSON 文件 `$WORK/history.json`。`suite` 从本次 `summary` 的 `formal` 字段读取。`run` 为最长 80 个字符的唯一运行名，以字母或数字开头，可包含字母、数字、点、下划线和连字符。`method` 记录方法版本及事先确定的候选选择策略。

以下示例只记录一题未产生补丁，便于检查交接。它不产生正式成功率。

```sh
python3 -I -B - "$WORK/history.json" <<'PY'
import json
import sys

with open("evaluation/miri/manifest.json", encoding="utf-8") as f:
    suite = json.load(f)["formal"]
history = {
    "schema": "miragent-miri-407-histories/1",
    "suite": suite, "run": "example-01",
    "method": {"version": "example-v1", "policy": "first candidate"},
    "submissions": [
        {"id": "M-019", "state": "no_patch", "source": None, "selection": {"attempts": 1}}
    ]
}
with open(sys.argv[1], "x", encoding="utf-8") as f:
    json.dump(history, f, ensure_ascii=False)
PY
python3 -I -B "$CLI" prepare --histories "$WORK/history.json" --out "$WORK/request.json"
python3 -I -B "$CLI" handoff --histories "$WORK/history.json" --request "$WORK/request.json" \
  --inputs "$WORK/inputs" --out "$WORK/bundle"
python3 -I -B "$CLI" score --histories "$WORK/history.json" --out "$WORK/preview.json"
```

每题最多一条提交。`selection` 是非空 JSON 对象，记录候选选择依据。对于 `delivered`，`source` 放入完整入口源码，换行使用 LF。对于 `no_patch` 或 `method_timeout`，`source` 必须为 `null`。M-274 和 M-361 共用输入，两题须提交相同的选择记录、状态与源码，测量时保留两个题号。

## 历史测量接口与计分

新测量请使用 [runner/run.py](runner/run.py) 的 measure 和 score。以下旧接口用于已签收的历史环境。由组织者保管原始导出和历史。`handoff` 核验输入后写出 `request.json`、`audit.json` 和 `candidates/`。受控评测端按 [measurement.json](measurement.json) 固定的版本加载已签收环境，使用请求和候选目录执行测量。版本清单中的历史文件名和传输标识用于校验回执，正式题目和计分分母由本版 [suite.json](suite.json) 决定。评测端保持其独立工作树。

拿到评测端的结果目录 `STORE` 与经独立渠道提供的清单摘要 `PIN` 后运行以下命令。

```sh
python3 -I -B "$CLI" score --histories "$WORK/history.json" \
  --evaluator "$STORE" --pin "$PIN" --out "$WORK/score.json"
```

- `rate` 为通过题数除以 407。`group_macro_rate` 先在各输入组内计算通过比例，再对 406 组等权平均。
- `no_patch` 和 `method_timeout` 计为失败。缺交、未测、评测端超时或其他未决结果会使全量两项通过率都保留为 `null`。回执身份不匹配会直接拒收。
- `by_evidence` 同时给出 82 道 `dual` 和 325 道 `specified` 题的分项结果。结论仅覆盖登记过的配置和观测点。

## 复核资料

| 材料 | 用途 |
| --- | --- |
| [manifest.json](manifest.json) · [tasks.jsonl](tasks.jsonl) · [environment.json](environment.json) | 发布版本、逐题入口及运行环境 |
| [admission.json](admission.json) · [coverage.csv](coverage.csv) · [heldout.jsonl](heldout.jsonl) | 验收记录、覆盖统计、测试调度与摘要 |
| [validation.json](validation.json) | 用现版计分器复算 10 组受控对照，共 20,539 份执行记录。两组全量正对照各通过 407 题，两组全量负对照各拒绝 407 题。数据用于核验计分器，不代表模型表现。 |
| [isolation.json](isolation.json) | 首次发布输入时的隔离检查历史摘要。此后评测端测试已公开 |

离线入口只读测量记录。实测由独立运行器执行。参考修复、历史答卷、原始受控观测和凭据不随题集分发。
