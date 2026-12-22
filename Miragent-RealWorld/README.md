# Miragent Real-world Dataset

**119 题，111 个计分组，106 个 crate，172 个评测目标，456 项目标配置。** 其中 A 系列 90 题，L 系列 29 题。两套评分协议共用同一份可见输入。

[按题号浏览](inputs/) · [正式清单](../evaluation/realworld/P5.145/tasks.jsonl) · [评测说明](../evaluation/realworld/README.md) · [按包名查题和许可](NOTICES.md) · [来源与摘要](notices.jsonl)

## 取用输入

方法端只接收相应题号下的 Rust 文件，保留原有目录层级。以 [A-001](inputs/A-001/) 为例，可以直接复制该目录，也可从仓库根导出至仓库外的新目录。

~~~sh
python3 -I -B evaluation/realworld/dataset.py export --out ../rw-example --id A-001
~~~

省略 `--id A-001` 可一次导出全部 119 题。可见输入仅含 2,901 份经过筛选和遮蔽的 Rust 文件。部分注释、文档和测试区域以空格遮蔽，保留字节位置和行号。请保持遮蔽区域及文件路径不变，避免自动清理空白或统一换行符。评测端会把允许的改动还原至原始工程。输入目录本身没有完整的 Cargo 工程。

[原始包](sources/)、清单、评测代码和历史材料供数据复核与评测使用。请将这些材料与方法端隔离。

## 评分版本

| 入口 | 用途 | 题级语义检查合计 |
|---|---|---:|
| [dataset.py](../evaluation/realworld/dataset.py) | **fr-8 默认**，含 248 个保持项和 3 个纠正项 | 251 项 |
| [dataset_fr7.py](../evaluation/realworld/dataset_fr7.py) | fr-7 兼容基线 | 124 项 |

两个版本的目标及输入一致，评分合同分开管理。记录实验时请注明评分版本。[语义测试](../evaluation/realworld/runner/semantic/)和[运行器](../evaluation/realworld/runner/)仅供评测端使用。

**Miri 目标检查与语义检查分别计入每题判定。** 前者检查指定执行路径上的未定义行为（UB）和运行结果，后者核对功能行为。克隆后可运行 fr-8 的全部 251 个语义子项和 L-038 随原包提供的 6 项目标配置。另有 450 项配置依赖评测端单独保管的测试程序，原因见[测试公开范围](../README.md#测试公开范围)。计算正式修复率还需取得同一提交的[目标测量回执](../evaluation/realworld/runner/targets/)。

## 来源与完整性

本目录沿用 [P5.139 正式清单](https://github.com/jiuxiyan/Miragent-Dataset/blob/58efa1aafea21570a6847677a7b57bb3607e54f1/evaluation/realworld/P5.139/tasks.jsonl) 与 [P5.145 语义清单](https://github.com/jiuxiyan/Miragent-Dataset/blob/58efa1aafea21570a6847677a7b57bb3607e54f1/evaluation/realworld/P5.145/tasks.jsonl)。两版原始导出的文件路径和内容逐一相同。[历史提交](https://github.com/jiuxiyan/Miragent-Dataset/tree/58efa1aafea21570a6847677a7b57bb3607e54f1) 对应归档分支 `codex/archive-main-before-miri-407`。

119 条归档记录按文件名和 SHA-256 核对后保留 111 个原始 `.crate` 包。同一份包可以对应多道题，例如 [A-108](inputs/A-108/)、[L-015](inputs/L-015/) 和 [L-016](inputs/L-016/) 共用一份发行包和一个计分组。各题仍保留独立目录和题号。

[许可与来源表](NOTICES.md) 列出逐包作者、许可声明和随附文件。[机器清单](notices.jsonl) 每行对应一个发行包，`archive` 相对本目录，`tasks` 列出关联题号。包内原始声明和仓库已有的补充文本均保持原样。
