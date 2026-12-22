# Real-world fr-8 本地评测

本目录包含 [全部 251 项语义测试](semantic/README.md)、构建清单、运行器及[目标结果交接规则](targets/README.md)。每题先按 [fr-8 历史格式](../P5.145/PROTOCOL.zh.md) 唯一选择补丁，将可编辑区域的改动还原到原始包，然后在独立目录实测。逻辑配置 ID 沿用登记版本，实际编译器、系统、SDK、重建工具与本轮执行记录另存。

**输入隔离**　这里含测试源码和断言。待测方法只接收 [export](../README.md#导出方法输入) 导出的当题文件。评测端保管仓库和运行记录。请在独立、可丢弃的环境执行经过审查的提交，不要在存放个人数据或凭据的环境中直接运行不可信代码。

## 安装

从仓库根目录运行。静态核验和离线复算使用 Python 3.9+ 标准库。实测需要 Apple Silicon macOS、Xcode 命令行工具、Rustup、Rosetta 和系统 `sandbox-exec`。没有针对 Linux 或 Windows 原生运行的验证结果。

```sh
R=evaluation/realworld/runner
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB "$R/run.py" verify
python3 -IB "$R/setup.py" --runtime "$WORK/runtime"
python3 -IB "$R/run.py" doctor --runtime "$WORK/runtime"
```

`setup.py` 使用 Rustup 安装缺少的[固定工具链](compilers.json)，按锁文件获取 crates.io 归档，验证 SHA-256，并在仓库外构建 Xargo 及新旧版 Miri 系统库。`nightly` 路由固定到 `nightly-2025-12-23` 的二进制。其他版本从 2020 年至 2025 年，详见清单。运行目录可以复用。工作目录及路径以真实绝对路径为宜。

`--offline` 仅使用已安装的工具链、Cargo 缓存和 `runtime/cache/` 中的 `<包名>-<版本>.crate`。依赖按每次构建的锁文件筛选。运行候选时进程禁网，并对已装配的客户端和候选源目录限制写入。每次测量前后核对材料摘要。使用 `--strict` 时额外核对历史宿主和支持文件，旧系统库中的构建路径也可能影响严格核对。

## 原包校准

无需提交即可检查安装和全部语义用例。可重复传 `--id` 选择题目。

```sh
python3 -IB "$R/run.py" calibrate --runtime "$WORK/runtime" --out "$WORK/smoke" --id A-001
python3 -IB "$R/run.py" calibrate --runtime "$WORK/runtime" --out "$WORK/calibration" --jobs 3
```

全量校准读取 119 份原包，在原始行为上核验全部 251 个子项。预期 248 个保持项通过，A-089 的一个纠正项识别行为差异，L-014、L-015 各有一个纠正项识别错误结果。`calibration.json` 的 `unexpected` 应为空数组。出现意外结果时命令返回失败。此步骤不使用模型、不执行外置目标、不生成正式方法分数。

## 实测提交

将 `HISTORY` 设为评测端已封存的 fr-8 历史文件路径。`--jobs` 控制同时处理的题数，默认 1，可选 1 至 4。先核验请求，再执行测量。

```sh
python3 -IB evaluation/realworld/dataset.py prepare --histories "$HISTORY" --out "$WORK/request.json"
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" --histories "$HISTORY" \
  --out "$WORK/run" --jobs 2 > "$WORK/receipt.json"
```

默认运行当前提交的全部语义测试及可本地执行的原包目标。只测语义时追加 `--semantic-only`。只有 `delivered` 候选进入实际运行。后续评测使用新的输出目录。

正式计分需要 456 项目标配置与 119 个语义槽。L-038 的 6 项可本地运行，其余 450 项使用外置测试客户端，需由独立评测端提供同一请求的目标回执。本地有语义结果时仍会保留缺测项。需要合并时，将 `TARGET_STORE` 指向[目标存储](targets/README.md#独立评测端交付)，并从独立渠道取得 `TARGET_PIN` 后执行下列命令。

```sh
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" --histories "$HISTORY" \
  --targets "$TARGET_STORE" --targets-pin "$TARGET_PIN" --out "$WORK/with-targets" --jobs 2
```

## 读取与复算

| 文件 | 内容 |
|---|---|
| `request.json` | 候选、题号、任务和每个必测项的身份 |
| `semantics.json` | 每题的语义结果、各子项判定、`semantic_rate`，独立于目标检查 |
| `score.json` | fr-8 评分器的原始报告，含 `rate`、`group_macro_rate` 和未决清单 |
| `store/manifest.json`、`store/objects/` | 本轮逐项观测与按摘要保存的原始字节流 |
| `measurement.json` | 本轮运行器与环境身份、各题实际调用摘要、外部目标来源及两个结果摘要 |

`semantic_rate` 按 119 题统计，每题所有语义子项均通过才计入分子。明确未提交补丁、方法超时或无效修改按原规则计失败。缺题或缺少有效语义观测使该指标保留为 `null`。正式修复率还要求每个目标通过，独立于语义指标。`component_outcomes` 只统计实际收到判定的子项。

由执行者将 `receipt.json` 中的 `pin` 和 `audit_pin` 分别交给复算者，后者使用同一仓库版本和同一份历史。`pin` 核对评分存储，`audit_pin` 另外核对运行器记录和两份报告。请从可信渠道取得摘要。

```sh
python3 -IB "$R/run.py" score --histories "$HISTORY" --run "$WORK/run" \
  --pin "$PIN" --audit-pin "$AUDIT_PIN"
```

若只需复算原始 fr-8 评分，也可运行 `python3 -IB evaluation/realworld/dataset.py score --histories "$HISTORY" --evaluator "$WORK/run/store" --pin "$PIN"`。两个命令都不重新运行 Rust。
