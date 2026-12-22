# Miragent Miri Dataset

本集包含 **407 道 Rust 程序修复题、406 个输入组、455 项官方配置**。每道题提交一份修复后的 Rust 入口文件。程序须在该题的全部配置下正常返回，并满足题面规定的接口与行为要求。

**只向待测方法提供 [inputs/](inputs/) 的内容。** 请将输入独立导出或挂载到隔离目录。禁止向待测方法提供 `upstream/`、题目索引、配置表、评测目录或仓库历史。上游文件含原题注释及预期诊断，可能直接暴露错误位置。

## 读取和提交

在仓库根目录使用 [评测工具](../evaluation/miri/README.md) 核验数据并导出输入。导出目标应为尚不存在的仓库外目录。

```sh
python3 -I -B evaluation/miri/dataset.py verify
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -I -B evaluation/miri/dataset.py export --out "$WORK/inputs"
```

1. 逐行读取 [inputs.jsonl](inputs/inputs.jsonl)。`entry` 相对于导出根目录，`editable` 中的唯一路径相对于题号目录。请按清单取题，题号不连续。
2. 阅读题号目录中的 `REQUIREMENTS.md`。只提交入口文件的 UTF-8 全文，保留声明的接口、核心操作及只读模块。示例见 [M-019 题面](inputs/M-019/REQUIREMENTS.md) 和 [入口](inputs/M-019/src/main.rs)。
3. 保持原目录层级。M-321 的入口为 `src/nested/main.rs`，M-330、M-331、M-347 的入口为 `src/nested/nested/main.rs`。这四题各有 5 个只读 `utils/` 文件。其余题的入口均为 `src/main.rs`。

实验组织者按 `input_group` 划分数据。M-274 和 M-361 共用一组，须共享候选选择记录及提交源码，评测端分别测量两个题号。其余输入组各有一道题。

## 评测端

实际语义测试在 [runner/fixtures/](../evaluation/miri/runner/fixtures/)，行为观测规则在 [runner/rules/](../evaluation/miri/runner/rules/)。例如 [M-019](../evaluation/miri/runner/fixtures/M-019/) 同时有继承测试、行为保持和独立客户端。请按[安装与实测说明](../evaluation/miri/runner/README.md)运行，测试不在模型导出范围。

## 公开核验材料

| 文件 | 用途 |
| --- | --- |
| [index.csv](index.csv) | 每题一行。按 `id` 查类别、输入组、平台和证据类型。`source` 相对 `upstream/`，`entry` 相对 `inputs/`。`ui_count` 给出配置数，`ui_slots` 以竖线分隔配置标识。 |
| [configurations.jsonl](configurations.jsonl) | 每个 `slot` 一行。记录 `revision`、附加参数 `flags`、平台 `target`、完整有序参数 `arguments` 及上游预期诊断文件 `stderr` 的相对路径。 |
| [upstream/](upstream/) | 选中题目的上游 Rust 源码、对应的官方 `.stderr` 文件、共用的 5 个辅助模块及许可证。 |

361 题各有一项配置，44 题各有两项，M-120 和 M-122 各有三项。M-055 使用 `i686-unknown-linux-gnu`，其余 454 项配置使用 `aarch64-apple-darwin`。未命名的配置记为 `default`。

证据类型 `dual` 表示在原版和修复版均有定义的输入子域内进行对照，共 82 题。`specified` 表示按独立规范核对修复行为，共 325 题。检查结论只覆盖登记的输入和配置。

配置表中的 `source_sha256`、`input_sha256`、`expected_sha256` 分别校验上游源码、方法端入口和上游预期诊断的文件字节。官方参数保留上游相对路径，用 `OUT` 和 `SYSROOT` 表示输出目录和系统根目录。`arguments_sha256` 按下式复算。

```python
import hashlib
import json

payload = json.dumps(arguments, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

## 来源与授权

题目取自 [rust-lang/miri 的固定提交](https://github.com/rust-lang/miri/tree/2cab98f640cf916892286079ba58949d71fc639b/tests/fail)。方法端入口移除原题行注释，保留行号。上游材料沿用 [MIT](upstream/LICENSE-MIT) 或 [Apache-2.0](upstream/LICENSE-APACHE) 许可，导出目录亦包含两份许可文本。
