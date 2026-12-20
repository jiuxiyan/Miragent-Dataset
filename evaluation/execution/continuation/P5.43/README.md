# P5.43 · 同配置核查和受控审阅副本

[24 题主批次](results.csv) · [本批统计](summary.json) · [原锁编译输入](direct-inputs.csv) · [维护线索](changes.csv) · [44 题新增核查](review.csv) · [95 题有效副本](effective-views.csv) · [四份修订](amendments.json)

## 主排程的 24 题

18 题两类正常观察匹配，5 题主配置受阻，1 题解释器不支持。4 题沿用受控审阅材料，7 题新建，13 题暂缺完整审阅副本。运行期技术包仍缺目标回执和完整维护校准。技术齐备、可送审、交接、获准、新增、移出、净增、当前有效冻结均为 0，距 114 和 120 分别差 114、120。

- A-094、A-091、A-066 重新核对两端原锁及两份已登记正常客户端。在 12 个独立临时目录离线编译，每题每端两轮。实际读取的源码集合和注册表依赖版本集合逐端一致。两端文件数依次为 117 / 118、1 / 1、1 / 1。A-091 另有 1 个与登记维护记录相符的文件在两端原锁下读到。仅新增编译输入证据，保留原先主配置结果。
- A-024、A-026 的兼容工具链两轮正常对照各 8 项通过。A-022 的 8 项本机补充观察通过。三题均不将其他工具链或本机结果移入主配置。
- 延伸到其余 90 道运行期题的维护记录检查发现 18 题在原主配置中同时对应两端索引和编译输入。加上前 26 题中的 9 题以及上述 A-091 的原锁记录，合计 28 题有此类线索。不同配置分别记录，尚需逐题维护树校准。

## 审阅范围

对原来 44 题的 1,651 份旧版源文件补查。新增 **19 题、357 份**受控审阅文件，范围从 76 题升至 **95 题、1,527 份**文件。A-002 也有源码审阅副本，仍缺原题入口。各题仅保留完整的受控副本，剩余 25 题共 70 个文件仍有范围、条件编译、语法、标识或文档疑点。模型放行 0。

额外检查依据包含 Rust 词法区间、解析结果、原始行列位置和两轮编译输入。只有可确认的测试专用文件才能整件排除。保护许可证和行号，不展开宏。针对树解析疑点，增加独立 Rust 词法比对和语法解析，必要时使用锁定 rustc 的仅根文件解析模式。历史副本 A-044、A-090、A-098、A-116 各有一处语法复核未通过，重建时将测试项前置属性与测试项同时处理。旧版和原件未覆盖。复核现有 1,527 份文件，1,526 份经 syn 解析，1 份使用 rustc 根文件解析。语法通过不代表已核准向模型提供的诊断、检索资料或说明文本。

## 复验

从 `evaluation/execution` 运行下列命令。变更线索的 90 题覆盖后续各主批次，用来共用同一套检查。后续批次不重复计数。

```sh
python3 -B continuation/change_links.py --phase 43
python3 -B continuation/direct_reads.py
python3 -B continuation/projections.py
python3 -B continuation/review_recheck.py
python3 -B continuation/profile_cases.py
```

受控复核需要原始归档、macOS 工作目录和上一轮的两项 0.23.2 解析器。维护、编译和主批次核查分别加 `--private`。以下命令只构建词法校验器，检查受控副本，不会运行被审阅源码。

```sh
lexdir=$(mktemp -d)
cargo +nightly build --manifest-path continuation/lexical/Cargo.toml --target-dir "$lexdir" --offline --locked
cargo +nightly test --manifest-path continuation/lexical/Cargo.toml --target-dir "$lexdir" --offline --locked
python3 -B continuation/projections.py --tool "$lexdir/debug/review_tokens"
python3 -B continuation/review_recheck.py --tool "$lexdir/debug/review_tokens"
```
