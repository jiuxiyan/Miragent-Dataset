# Miri 原始题复跑 · 2026-12-20

v1 的 [409 道候选](../../../Miragent-Miri/README.md) 共有 457 项 UI 配置。固定测试来源为 [rust-lang/miri 2cab98f](https://github.com/rust-lang/miri/tree/2cab98f640cf916892286079ba58949d71fc639b/tests/fail)，每份 Rust 原件、预期诊断和辅助模块按上游内容保留。这里验证原始负例，正式准入另需同题参考和语义证据。

| 检查 | 题 | 配置 | 独立进程 | 结果 |
|---|---:|---:|---:|---|
| 三轮原始 UI 测试 | 409 | 457 | 1,371 | 所有配置三轮符合官方预期 |
| 隔离目录重新构建驱动、禁网复跑 | 409 | 457 | 457 | 全部匹配，四轮原始标准错误字节相同 |
| v1 的去注释主文件 | 409 | 457 | 457 | 首条 UB 消息、主位置行列与原始测试相同 |

363 道单配置，44 道双配置，2 道三配置。M-055 使用 i686-unknown-linux-gnu 的 Miri 标准库，遵守其排除 64 位的声明。其余 456 项用 aarch64-apple-darwin。没有跳过 revision，没有将各轮计为不同的题。结论限于固定环境下的独立重复，不涵盖所有调度、随机种子或平台。

## 判定与复核

- 使用官方 [tests/ui.rs](https://github.com/rust-lang/miri/blob/2cab98f640cf916892286079ba58949d71fc639b/tests/ui.rs) 的 Fail 模式与原始诊断归一化器，保留源码注解、逐配置参数及完整预期输出检查。只选择本次文件，驱动入口仅调用 tests/fail，解释器路径改经只记录参数及结果的转发器。未更新预期输出。没有为通过检查额外关闭任何 Miri 检查。
- [工具与环境](environment.json) 固定 nightly-2026-03-02 发行组件和 ui_test 0.30.3。上游开发用的 rustc 提交与该 nightly 不同，记录中分开列出。每轮在新目录运行。退出码必须为 1、首条错误必须为 Undefined Behavior，官方 UI 必须判定成功。仅非零退出、其他错误、未匹配注解均不合格。
- [逐配置回执](receipts.jsonl) 的 ui_receipts 按 r1、r2、r3、rebuild 排列。四份独立回执共用同一个 stderr_sha256。input_receipt 是另一次输入核对，以原相对路径使用去注释后的入口字节和同一组参数，不拿已删注释的文件去比对带注释的整段输出。
- 在仓库根执行 `python3 -I -B evaluation/miri/replay/verify.py` 离线核验成员、配置和公开摘要。在受控端追加 `--controlled "$MIRI_VAULT"` 回读逐次回执、源文件、两路输出和官方 UI 判定。原始日志仅在维护端存放。公开核验不执行测试程序。
