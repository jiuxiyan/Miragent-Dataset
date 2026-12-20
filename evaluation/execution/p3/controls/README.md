# P3 公开合法行为对照

B02–B05 的 10 条题目共 11 组对照，旧端和参考端各 11 份回执。**22 个端点都在离线环境完成依赖解析、类型检查和 Miri 运行，满足程序内断言和完整标准输出检查。** A-117 分 dev 与 release 两组。主回执按端点各记一次。另用独立临时目录完整重跑，除耗时外 22 份结果逐项一致，未重复计数。两条 API 变更记录使用显式适配，八条使用相同的客户端配置。这里只检验正常调用，未执行目标程序、隐藏回归或修复实验，未改变任何准入决定。

## 对照与边界

| 编号 | 旧版 → 参考端 | 已通过的公开检查 | 解释范围 |
|---|---|---|---|
| [A-065](public/A-065.rs) | nanorand 0.6.0 → 0.6.1 | 两个种子交错调用后，独立同种子实例重放。逐一断言 15 个完整的 64 位返回值 | 固定小端已知值，未调用共享或线程局部生成器 |
| [A-118](public/A-118.rs) | rand_core 0.4.0 → 0.4.2 | 验证两次三字节填充、其间两次取值、明确的成功返回、下一次取值及位置 1、4、5 | aarch64 小端，关闭默认特性。结果不能外推到 x86 分支 |
| [A-007](public/A-007.rs) | claxon 0.3.1 → 0.3.2 | 单声道 8 kHz、16 位静音块，核对 64 个零样本及流结束 | 输入由 128 个零字节独立编码为 FLAC，已校验解码结果。只覆盖合法常量块 |
| [A-019](public/A-019.rs) | reorder 1.0.3 → 1.1.0 | 4 种有效排列，逐一检查 24 个源元素的去向和返回后的索引 | 单独覆盖恒等、逆序、双环及单环 |
| [A-073](public/A-073.rs) | abox 0.4.0 → 0.4.1 | 4 次更新，旧读数保持 17，新读数最终为 22 | 单线程。两端 Miri 均警告整数转指针可能影响检测覆盖，警告保留 |
| [A-117](public/A-117.rs) | obstack 0.1.3 → 0.1.4 | 三个普通整数分配，先验证读回，再分别修改，检查其他值保持。两端 dev 和 release 的调试断言标志依次为真和假 | Miri 忽略优化等级。两个 profile 的结果仅反映解释执行及其生效的配置 |
| [A-005](public/A-005.rs) | bra 0.1.0 → 0.1.1 | 只切换读取器的类型别名，在相同内存输入上检查单字节和切片 | 参考端使用 renamed 特性。原客户端的类型名不再可用，存在源码兼容性变化 |
| [A-036](public/A-036.rs) | i_tree 0.9.0 → 0.10.0 | 旧端通过 Tree 查值，参考端通过 KeyExpTree 在键有效期间查值，空状态及插入后的查询都符合预期 | 参考端使用 keyed 特性。仅比较单元素集合操作，未证明内部节点接口等价 |
| [A-020](public/A-020.rs) | rgb 0.8.18 → 0.8.20 | 检查两个像素的长度、全部 6 个字节与首像素视图 | 参考端保留默认 as-bytes，恢复原有 bytemuck 1.2.0 的本地路径依赖 |
| [A-068](public/A-068.rs) | ref-swap 0.1.2 → 0.1.4 | 顺序核对两个静态整数和可选引用的读写及最终状态 | 普通 Apple Silicon 构建未启用 loom。新锁中未激活的 loom 为 0.7.2，历史锁为 0.7.3 |

本轮全部工作锁均为新客户端使用 Cargo 离线生成，保存在 [locks.json](locks.json)。A-073 和 A-117 的原始输入工程缺锁，后补的旧端锁仍保留在 evaluation/locks。A-007 和 A-019 的参考发行包按 [endpoints.csv](../../../data/endpoints.csv) 验收。历史工程的归属与原锁另行核对。本次新增公开客户端不取代历史工程。

A-020 的首次环境检查曾解析至本地较新的 bytemuck。确定历史依赖后，最终回执采用恢复材料第 15 卷 ART-0377 的 bytemuck 1.2.0 原版归档。其 SHA-256 为 `37fa13df2292ecb479ec23aa06f4507928bef07839be9ef15281411076629431`，与本地注册表索引相符。A-068 使用 Cargo 平台筛选保留条件依赖声明，实际构建只有客户端与对应发行包，不使用伪造依赖或修改发行源码。两项均不代表历史环境已完整复原。

## 回执与复核

[receipts.jsonl](receipts.jsonl) 逐端保存案例与版本、发行包和公开测试摘要、锁与清单摘要、工具链、实际依赖与特性、命令、退出码、阶段耗时和控制程序输出。Cargo 元数据只保留核对后的包和特性。每阶段的标准错误按 SHA-256 索引到 [receipts.stderr.json](receipts.stderr.json)，相同内容只保留一份。临时目录和用户目录已脱敏。回执与索引仅用于评测端核对，不提供给模型。

本次目标为 aarch64-apple-darwin。rustc 1.94.0-nightly 与 Miri 0.1.0 对应 4f14395c37，Cargo 1.94.0-nightly 对应 3861f60f6。使用默认 Miri 种子及空 MIRIFLAGS 和 RUSTFLAGS。各阶段命令耗时合计 12.278 秒，不含审读、准备或归档时间。每个端点单独解包，客户端文件与发行源码分离，核对实际 Cargo 解析路径并拒绝未核准的依赖、构建脚本和过程宏。

从仓库根目录执行以下检查。前两条只读取已有文件，不运行 Rust。第三条同时核验 reference 发行包与第 15 卷的依赖归档。Python 3.9 和 3.10 需安装 tomli。

```sh
python3 evaluation/execution/p3/controls/paired.py
python3 evaluation/execution/p3/controls/test_paired.py
python3 evaluation/execution/p3/controls/paired.py --reference-dir reference
```

如需重新运行，准备相同平台上的 Miri 工具链和 sysroot，核对 nightly 的实际版本，并准备本地 Cargo 稀疏索引。下例将回执和标准错误写到两个新文件。可用 --materials 指定含原始第 15 卷的 materials 目录，--registry 指定本地 Cargo registry 目录。缺少对应发行包或锁摘要不匹配时停止。依赖解析失败会单列该阶段，后续阶段不记为通过。

```sh
RUSTUP_TOOLCHAIN=nightly python3 evaluation/execution/p3/controls/paired.py \
  --reference-dir reference --run ../p3-controls.jsonl
python3 evaluation/execution/p3/controls/paired.py --verify ../p3-controls.jsonl
```
