# Miragent Real-world Dataset

**P5.139 · fr-7 · 119 道 Rust 工程修复题**，覆盖 106 个 crate、111 个计分组和 172 个目标。每题须通过全部登记配置和普通功能检查。正式集由 90 道原冻结题和 29 道新增旧题组成。

[119 题总表](evaluation/realworld/P5.139/index.zh.csv) · [离线查看页](evaluation/realworld/P5.139/index.html) · [使用说明](evaluation/realworld/P5.139/README.md) · [版本清单](evaluation/realworld/P5.139/manifest.json)

## 读取正式集

| 用途 | 文件 | 口径 |
|---|---|---|
| 读取题目 | [tasks.jsonl](evaluation/realworld/P5.139/tasks.jsonl) | 每题一行，以 `a_id` 关联各表 |
| 核对目标配置 | [requirements.csv](evaluation/realworld/P5.139/requirements.csv) | 456 项，保留历史证据标记 |
| 核对普通功能 | [heldout.jsonl](evaluation/realworld/P5.139/heldout.jsonl) | 119 项判据，包含 124 个必检子项 |
| 复核评分范围 | [suite.json](evaluation/realworld/P5.139/suite.json) · [评分协议](evaluation/realworld/P5.137/README.md) | 575 项必检绑定，按题计分，另报组宏平均 |
| 划分数据 | [units.csv](evaluation/realworld/P5.139/units.csv) · [切分说明](evaluation/realworld/P5.138/README.md) | 107 个同源单元，进一步合并同名 crate 后为 104 个严格隔离单元 |

离线查看页下载后可直接用浏览器打开。它支持按题号、crate、证据类型和复核事项筛选。

## 快速核验

公开核验只需 Python 3.9 或更高版本的标准库。以下命令跳过约 7.3 GB 的历史 Git LFS 材料，不运行题目程序或模型。已有本地检出的读者可直接从仓库根目录执行两条 Python 命令。

```sh
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --branch main https://github.com/jiuxiyan/Miragent-Dataset.git
cd Miragent-Dataset
python3 -I -B evaluation/realworld/dataset.py summary
python3 -I -B evaluation/realworld/dataset.py verify --deep
```

方法端只使用隔离后的输入。以下命令将 119 题按编号导出到新的仓库外目录。评测清单、参考版本、日志和历史恢复包应留在评测端。

```sh
python3 -I -B evaluation/realworld/dataset.py export --out ../fr7-inputs
```

## 证据与历史材料

456 项配置中，223 项沿用历史记录，231 项依据受控回执，2 项依据兼容工具链配对。参考结果只能说明相应配置下的准入情况。本次发布未运行 Miragent，没有模型修复率。

- [正式准入快照](evaluation/realworld/P5.134/README.md) · [回执和修订更正](evaluation/realworld/P5.135/README.md) · [普通功能复核](evaluation/realworld/P5.136/README.md) · [发布文件校验和](evaluation/realworld/P5.139/SHA256SUMS)
- [原 A120 目录](Miragent%20A级数据集全量目录（120条）.md) · [A120 输入包](Miragent-A120/README.md) · [输入索引](Miragent-A120/index.csv) · [旧 L62 输入包](Miragent-L62/README.md) · [旧题最终去向](evaluation/realworld/P5.139/legacy62.csv)
- [历史恢复包](Miragent-Recovered-All-Materials/README.txt) 包含 19 个独立 ZIP 分卷。需要历史原件时，使用 Git LFS 取回，并按[分卷大小与 SHA-256](Miragent-Recovered-All-Materials/MATERIAL-VOLUME-SHA256.json) 核对。
- [早期评测记录](evaluation/README.md) 保留各阶段的筛选范围。当前分母以 [P5.139 的清单](evaluation/realworld/P5.139/) 为准。
