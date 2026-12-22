# Miragent Dataset

本仓库提供两套独立的 Rust 程序修复评测集。各自使用独立的题目清单、输入、验收记录和评分协议。实验结果按数据集分别报告。

| 正式评测集 | 题数 | 计分组 | 输入与原始材料 | 评测协议 |
| --- | ---: | ---: | --- | --- |
| **Miri Dataset** | **407** | 406 | [题目目录](Miragent-Miri/) · [逐题索引](Miragent-Miri/index.csv) | [Miri 评分与交接](evaluation/miri/) |
| **Real-world Dataset** | **119** | 111 | [题目目录](Miragent-RealWorld/) · [逐题索引](evaluation/realworld/P5.139/index.zh.csv) | [Real-world 评分与交接](evaluation/realworld/) |

- **Miri** 取自上游 Miri 测试，题号以 `M-` 开头。每题提供一个可编辑入口和行为要求，按 455 项官方配置及 407 项语义要求验收。
- **Real-world** 取自 106 个 Rust crate，保留 `A-` 和 `L-` 题号及多文件结构。默认使用 `fr-7`，也可显式选择 `fr-8`。两版共用同一批 119 题。

## 核验与导出

在仓库根目录执行以下命令。导出目的地应为仓库外的新目录。

```sh
python3 -I -B evaluation/miri/dataset.py verify --deep
python3 -I -B evaluation/realworld/dataset.py verify --deep
python3 -I -B evaluation/realworld/dataset_fr8.py verify --deep

WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -I -B evaluation/miri/dataset.py export --out "$WORK/miri"
python3 -I -B evaluation/realworld/dataset.py export --out "$WORK/realworld"
```

**待测方法只读取对应的导出目录。** 上游源码、预期诊断、原始工程、评测清单及 Git 历史供组织者核查。公开工具可核验题库、准备提交并复算评分。正式运行所需的隐藏用例、参考修复与原始测量记录由评测端隔离保存。

## 版本与归档

请记录 Git 提交、数据集名称和评测版本。早期建库与恢复材料保存在 [原主分支归档](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/archive-main-before-miri-407)，Miri 整改过程保存在 [开发分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/miri-dataset-v1)。正式名单以本分支上表的两份索引为准。
