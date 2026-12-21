# Miragent Miri Dataset · v1

[409 题新版评测入口与准入进度](../evaluation/miri/review-409/PROGRESS.md) · 功能评测复验中，旧版计数仅供对照。


[逐题索引 CSV](../evaluation/miri/v1/index.zh.csv) · [离线查看页](../evaluation/miri/v1/index.html) · [438 题清单](../evaluation/miri/v1/cases.jsonl) · [423 题语义子集](../evaluation/miri/v1/semantic.jsonl) · [排除记录](../evaluation/miri/v1/exclusions.csv) · [统计与版本](../evaluation/miri/v1/summary.json)

这套数据用于研究 Rust 程序修复。题目来自 [rust-lang/miri 的失败测试](https://github.com/rust-lang/miri/tree/2cab98f640cf916892286079ba58949d71fc639b/tests/fail)。每个 Rust 源文件算一道题，多种测试配置共享题号。Miri 与仓库内的 119 道 real-world 工程题分开统计。

## 选用哪份数据

| 用途 | 选择范围 | 题数 | 官方 UI 配置数 | 输入组数 |
|---|---|---:|---:|---:|
| 对齐既有 Miragent 实验的题目范围 | `historical` | 438 | 489 | 436 |
| 需要独立的局部语义检查 | `semantic` | 423 | 472 | 421 |

**423 题是 438 题的子集。** 另 15 题保留历史编号，在 [排除说明](../evaluation/miri/evidence/semantic-exclusions.csv) 中逐题说明。若研究问题限定为所有官方配置的首条错误都明确标为 Undefined Behavior，可在以上范围内加 `--only-ub`，分别保留 419 和 409 题。这个选项按上游预期诊断筛选，不代表在某一台机器上实际复现。

对语义子集，2026-12-20 重新检查了 423 份参考实现、1,269 个留出测试和 1,692 个错误对照。参考实现通过全部 601 个语义配置。每题的检查只覆盖选定的函数、类型或局部不变量。M-109 的四个错误对照均在编译时失败。详见[校准结果与证据边界](../evaluation/miri/README.md#语义校准)。本次没有运行修复模型。

## 快速查看与核验

下载 [index.html](../evaluation/miri/v1/index.html) 后可离线搜索和筛选。查看表格无需安装 Rust。以下命令只检出 Miri 所需目录，使用 Python 3.9+ 标准库，无需下载历史 Git LFS 包。

```sh
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --sparse --branch codex/miri-dataset-v1 https://github.com/jiuxiyan/Miragent-Dataset.git
cd Miragent-Dataset
git sparse-checkout set Miragent-Miri evaluation/miri
python3 -I -B evaluation/miri/dataset.py verify
python3 -I -B evaluation/miri/dataset.py summary
python3 -I -B evaluation/miri/test_dataset.py
```

已有分支检出时可直接执行最后三条命令。公开核验会离线重算 Git 目录对象、源码摘要、入选范围、配置、语义统计和索引。命令不执行 Rust 程序。官方失败测试故意包含非法行为，请将其当作测试数据保管。

## 导出方法输入

在仓库根目录执行。每次指定一个尚不存在的仓库外目录。

```sh
python3 -I -B evaluation/miri/dataset.py export --scope historical --out ../miri-438
python3 -I -B evaluation/miri/dataset.py export --scope semantic --out ../miri-423
python3 -I -B evaluation/miri/dataset.py export --scope semantic --only-ub --out ../miri-409
python3 -I -B evaluation/miri/dataset.py export --scope semantic --id M-002 --id M-373 --out ../miri-sample
```

按导出的 `inputs.jsonl` 读取题号、入口路径、Rust edition 和入口 SHA-256。一个最小读取示例如下。

```python
import json
from pathlib import Path

root = Path("../miri-sample")
for line in (root / "inputs.jsonl").read_text(encoding="utf-8").splitlines():
    task = json.loads(line)
    source = (root / task["entry"]).read_text(encoding="utf-8")
    print(task["id"], len(source.splitlines()))
```

- **方法端**只挂载导出目录。主文件移除行注释，保留行号。6 道依赖 `tests/utils` 的题连同必需模块导出，并保留相对路径深度。不要把所有题平铺为单文件。为便于审计，授权文本一并导出。
- **评测端**按题号从 [variants.jsonl](../evaluation/miri/v1/variants.jsonl) 和题目清单读取声明的配置及平台限制。模型输入中没有预期输出、类别、原题名、校准统计或参考答案。导出只规定输入格式，不能用来推断历史实验的提示词或还原完整官方测试驱动。
- **数据划分**使用 [groups.csv](../evaluation/miri/v1/groups.csv) 中的 `input_group`。将同组题放在同一个划分，避免相同代码同时出现在训练和评测中。公开测试可从上游检索，组内隔离无法消除预训练阶段的接触。

## 原始材料

[upstream/tests/fail](upstream/tests/fail) 保留完整快照，含 503 个 Rust 文件和 558 份官方预期输出。直接遍历该目录会把初筛排除的 65 个文件也算进去。请按清单取题。[upstream/tests/utils](upstream/tests/utils) 的 8 个辅助文件不计入题量。

上游源码和预期输出均按原字节归档，沿用 Miri 项目的 [MIT](upstream/LICENSE-MIT) 或 [Apache-2.0](upstream/LICENSE-APACHE) 授权。固定提交、筛选规则、版本差异、字段含义和复核方法见[评测说明](../evaluation/miri/README.md)。
