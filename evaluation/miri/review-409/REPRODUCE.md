# 从干净检出复核

在指定分支的检出中记录实际提交。由仓库根执行以下命令，依赖 Git 与 Python 3.9+ 标准库。

~~~sh
git rev-parse HEAD
git merge-base --is-ancestor ed56eac3a2797dc5ca276d10596138decad18c62 HEAD
shasum -a 256 -c evaluation/miri/review-409/SHA256SUMS
E=evaluation/miri/dataset_409.py
python3 -I -B "$E" verify --deep
python3 -I -B "$E" summary
WORK="$(mktemp -d)"
python3 -I -B "$E" export --out "$WORK/inputs"
shasum -a 256 "$WORK/inputs/inputs.jsonl"
~~~

使用 [manifest.json](manifest.json) 核对导出摘要和两个用途的套件标识。逐条对比固定队列、原语义表、官方参数顺序摘要、新测试身份、可编辑路径和只读辅助树。历史表保存在 formal-409，新表保存在本目录。v1 的 409 个 accepted 只描述历史协议。

## 受控维护

维护者在仓库外设置 REPO、MIRI_VAULT 和 PRIVATE_SUITE。MIRI_VAULT 必须是 v2 专用根，包含该版运行器、只读输入、三轮证据、独立签收的摘要和受控投影。原受控根另行只读保存。检查命令如下。

~~~sh
python3 -I -B "$E" verify --deep --controlled "$MIRI_VAULT" --legacy "$PRIVATE_SUITE"
~~~

这一命令核对受控版本和逐题材料，独立读取登记的参考存储及测量时封存的 pin，重扫隔离范围。上述核验不会补跑 Miri。新测量的命令与选择、交接规则见[评分协议](../formal-409/PROTOCOL.zh.md)。校准输出仅供评测器维护，不得当作方法成绩。

实测使用 nightly-2026-03-02、Miri 80381278a0 和同机复制并复核摘要的两套 sysroot。二进制与 UI 驱动清单见 [environment.json](../replay/environment.json)。运行器依赖 macOS 的 sandbox-exec 和禁网策略。目标配置中 i686-unknown-linux-gnu 一项，其余 456 项为 aarch64-apple-darwin。未在其他机器从零构建依赖。

## 差异与检查范围

- 新版将交接与编译路径统一到导出的相对路径。M-321 的入口为 src/nested/main.rs，M-330、M-331、M-347 为 src/nested/nested/main.rs。每题保留 5 份辅助源码。其余入口为 src/main.rs。只读材料删除或修改会使交接失败。
- 按上游原相对路径另做一次严格回放，使用原始参数顺序，只替换工作目录和同摘要 sysroot。首条诊断原文与位置均须匹配。导出相对路径的执行结果另列，不用地址归一化代替原路径的逐字检查。
- 隔离扫描覆盖两个评测目录、评测入口、两份数据集说明和导出树。与受控 Rust 文件比对完整摘要、去空白后至少 24 字符的语句片段和部分已登记比较值。短值、同义改写、模型训练或外部检索不在证明范围。扫描结果和校验和排除自身递归。命中只保留来源与计数，私有明细由维护端保管。
