# Miragent Dataset

两套独立的 Rust 程序修复评测集分别记录题目、输入、评测结果和版本。**Real-world 默认使用 fr-8。**

| 评测集 | 题数 | 计分组 | 模型输入 | 评测端 |
| --- | ---: | ---: | --- | --- |
| [Miri Dataset](Miragent-Miri/) | 407 | 406 | [单文件入口及约束](Miragent-Miri/inputs/) | [公开运行器](evaluation/miri/runner/) · [提交协议](evaluation/miri/) |
| [Real-world Dataset](Miragent-RealWorld/) | 119 | 111 | [多文件 Rust 源码](Miragent-RealWorld/inputs/) | [fr-8 运行器](evaluation/realworld/runner/) · [提交协议](evaluation/realworld/) |

[发布验收与复现步骤](evaluation/VALIDATION.md)列出两套测试的覆盖范围、预期结果和输入隔离检查。

## 从克隆到评测

在仓库根目录运行。核验、导出和离线计分使用 Python 3.9+ 标准库。编译和实测环境为 Apple Silicon macOS，另需 Rustup 和 Xcode 命令行工具。Real-world 的跨架构用例需要 Rosetta。

### 1. 核验并隔离模型输入

```sh
python3 -IB evaluation/miri/dataset.py verify --deep
python3 -IB evaluation/realworld/dataset.py verify --deep

WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB evaluation/miri/dataset.py export --out "$WORK/miri-inputs"
python3 -IB evaluation/realworld/dataset.py export --out "$WORK/realworld-inputs"
```

**模型只接收对应导出目录中的当题文件。** 在独立账户或隔离环境评测。不要把整仓、Git 历史、原包、`evaluation/`、其他题或运行产物提供给模型。语义测试和观测规则已公开，使用公开测试调参的成绩需单列，并记录方法版本、数据来源与接触范围。

### 2. 准备评测环境

```sh
M=evaluation/miri/runner
R=evaluation/realworld/runner
python3 -IB "$M/run.py" verify
python3 -IB "$R/run.py" verify
python3 -IB "$M/setup.py" --runtime "$WORK/miri-runtime"
python3 -IB "$R/setup.py" --runtime "$WORK/realworld-runtime"
```

按需安装其中一套即可。首次准备会联网获取固定工具链和经过摘要校验的依赖。可以用 [Miri 的单题示例](evaluation/miri/runner/README.md#实测和离线复算) 或 [Real-world 的原包校准](evaluation/realworld/runner/README.md#原包校准) 检查安装，无需模型或参考修复。

### 3. 测量已封存的提交

`M_HISTORY` 和 `R_HISTORY` 分别指向按上表协议准备的两份提交历史。输出目录必须尚不存在。

```sh
python3 -IB "$M/run.py" measure --runtime "$WORK/miri-runtime" \
  --histories "$M_HISTORY" --out "$WORK/miri-result" --jobs 2
python3 -IB "$R/run.py" measure --runtime "$WORK/realworld-runtime" \
  --histories "$R_HISTORY" --out "$WORK/realworld-result" --jobs 2
```

- **Miri** 可本地运行 [407 题](Miragent-Miri/index.csv) 的 455 项官方配置和全部语义检查。全量交付时共执行 5,013 次。`score.json` 报告逐题判定、407 题通过率与 406 组宏平均。
- **Real-world** 可本地运行 [119 题全部 251 项语义检查](evaluation/realworld/runner/semantic/) 和 L-038 自带的 6 项目标配置。`semantics.json` 单独给出语义结果。正式修复率还需要其余 450 项[独立目标测量](evaluation/realworld/runner/targets/)，由同一请求对应的评测端提供。只评语义时可在命令后追加 `--semantic-only`。合并独立测量时可在上述命令追加 `--targets "$STORE" --targets-pin "$PIN"`。有未决题时，`score.json` 中的整体修复率和组宏平均保留为 `null`。

## 版本与归档

请记录 Git 提交、运行器和实际环境摘要。Real-world 兼容入口 [dataset_fr7.py](evaluation/realworld/dataset_fr7.py) 保留 124 项语义检查的原版协议。两版使用相同的 119 题输入，结果与回执按版本管理。

早期建库及恢复资料见 [原 main 归档](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/archive-main-before-miri-407)，Miri 整改历史见 [开发分支](https://github.com/jiuxiyan/Miragent-Dataset/tree/codex/miri-dataset-v1)。
