# Miri 本地语义评测器

本目录包含 407 题的实际测试、入口与行为观测规则、观测器源码补丁和构建程序。输入格式与[公开评分入口](../README.md)一致。运行器直接调用 [scoring.Round](../scoring.py)，根据本次实际构建生成单独的测量和报告标识。评分不需已有的受控工作目录、历史存储或参考实现。

**实验隔离**　只把单独导出的题目输入提供给待测方法。测试、观察规则和预期值现已公开，请在读取该目录之前确定方法版本和最终提交。公开后无法依靠材料保密来排除针对测试的适配。

## 核验与安装

从仓库根目录运行。`verify` 和 `score` 使用 Python 3.9+ 标准库，无需安装 Rust。核验逐项比对题号、上游输入、目标配置、语义模块、观察点、客户端及执行参数。一次全量交付安排 5,013 次执行，分为 455 次官方目标、581 次继承测试、1,737 次行为保持测试、455 次入口观察及 1,785 次独立行为观察。

```sh
R=evaluation/miri/runner
WORK=$(mktemp -d)
WORK=$(cd "$WORK" && pwd -P)
python3 -IB evaluation/miri/dataset.py verify
python3 -IB "$R/run.py" verify
```

实测需要 Apple Silicon macOS、Xcode 命令行工具、Rustup、系统 `sandbox-exec`、`tar`、`patch` 和 `curl`。请在单独的评测账户或隔离机器上处理可信样本。运行器沿用禁网配置，测试进程仍具有其账户的本机文件访问权限。请勿在个人工作环境中直接运行来源不明的提交。

```sh
python3 -IB "$R/setup.py" --runtime "$WORK/runtime"
python3 -IB "$R/run.py" doctor --runtime "$WORK/runtime"
```

安装会联网准备 `nightly-2026-03-02`、`miri` 和 `rust-src`，核验[固定工具链](../environment.json)。构建脚本校验 Rust 提交 `80381278a08582356c13b0f52af92d27c567c230` 的源归档及对应的 `rustc-dev`，在本地副本应用[观测补丁](observer/observer.patch)，逐文件比对[源码摘要](observer/sources.json)，使用锁定依赖构建观测器和[语法分析程序](spans/src/main.rs)，再生成宿主及 `i686-unknown-linux-gnu` 两个 Miri sysroot。

已有安装及 Cargo 依赖缓存时，可用 `setup.py --runtime "$WORK/runtime" --offline --archives "$ARCHIVES"`。归档目录须包含 `rust.tar.gz` 和 `dev.tar.xz`，下载位置与校验值见 [setup.py](setup.py)。每次安装均使用仓库外的全新目录。请保留构建目录和 `runtime.json`。编译路径等差异可能导致重建后的二进制与系统库摘要不同。`doctor` 检查构建后有无变更，并单列 sysroot 与历史记录的比较结果。

## 实测和离线复算

已有 [history.json](../README.md#提交格式) 时，放到 `$WORK/history.json`。以下示例可代替这一步，提交 M-019 的原始方法输入以核查目标拒绝分支。示例不含修复答案。

```sh
python3 -IB - "$WORK/history.json" <<'PY'
import json, sys
from pathlib import Path
suite = json.loads(Path("evaluation/miri/manifest.json").read_bytes())["formal"]
src = Path("Miragent-Miri/inputs/M-019/src/main.rs").read_text(encoding="utf-8")
history = dict(schema="miragent-miri-407-histories/1", suite=suite,
               run="unchanged-019", method=dict(version="control", policy="unchanged"),
               submissions=[dict(id="M-019", state="delivered", source=src,
                                 selection=dict(attempt=1))])
with open(sys.argv[1], "x", encoding="utf-8") as out:
    json.dump(history, out, ensure_ascii=False)
PY
```

```sh
python3 -IB "$R/run.py" measure --runtime "$WORK/runtime" \
  --histories "$WORK/history.json" --out "$WORK/result" > "$WORK/receipt.json"
cat "$WORK/receipt.json"
PIN=$(python3 -IB -c 'import json,sys;print(json.load(open(sys.argv[1]))["pin"])' "$WORK/receipt.json")
python3 -IB "$R/run.py" score --histories "$WORK/history.json" \
  --run "$WORK/result" --pin "$PIN" > "$WORK/recomputed.json"
python3 -IB - "$WORK" <<'PY'
import json,sys
from pathlib import Path
root = Path(sys.argv[1])
report = json.loads((root / "recomputed.json").read_bytes())
assert report == json.loads((root / "result/score.json").read_bytes())
print(report["outcomes"])
PY
```

- `measure` 只执行 `delivered` 项。输出目录必须在仓库外且尚不存在。默认串行，可用 `--jobs 2` 至 `--jobs 4` 并行处理不同题目，每题仍按登记顺序完整执行。工具不足或观测不完整会保留未决状态。
- `measurement.json` 记录公开套件、运行器、实际运行环境、测量与报告身份。`request.json`、`audit.json` 和 `schedule.json` 登记测量请求与调度，`runs/` 保存编译树、原始输出和观测流。`store/manifest.json` 是评分存储，`score.json` 为逐题报告。请将这些运行产物与答卷一并留在评测端。
- 由执行者将标准输出中的 `pin` 单独交给复算者。复算需同一版代码、原始提交、`measurement.json`、`request.json`、`audit.json` 与评分存储。它检查测量绑定并重新评分，不再次调用 Rust。不要用待验证的存储自行生成可信摘要。
- 历史测量和本地构建各有身份。使用本目录的 `score` 读取本地结果。分母固定为 407 题和 406 组。任一未决使整体题率和组宏平均留空。上例仅有一道交付，预期为一次 `target_rejected` 和 406 个 `not_run`。
- [probes.jsonl](probes.jsonl) 中的 `bindings` 保留原始客户端绑定所需的文件名及内容摘要。实际随附文件仅含测试和观测所需材料。独立观察在 [rules/](rules/) 中，Rust 测试与独立客户端在 [fixtures/](fixtures/) 中。观测器的上游代码沿用 [MIT](observer/LICENSE-MIT) 或 [Apache-2.0](observer/LICENSE-APACHE) 许可。
