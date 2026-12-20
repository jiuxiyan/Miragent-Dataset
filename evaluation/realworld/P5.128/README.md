# P5.128 · 旧 46 题第一批（6 题）

| 首次新增 | 恢复 | 撤回 | 修订 | 去重 | 暂缓 | 有效旧题累计 | 正式集总数 |
|---|---|---|---|---|---|---|---|
| 1（L-014） | 6 题的原版包与发行对照包，共 12 个归档树、24 个构建上下文 | 0 | 2（L-014 r1 已采用；L-049 r1 已写、未能验证） | 0 | 5（受阻 3、待决策 2） | 1 | 91（85 组、135 个目标、264 项配置） |

原 90 题的四张累计表与 256 行配置表逐字节不变，只在其后追加 L-014。

[执行计划](../plan46/PLAN.md) · [逐题安排](../plan46/queue.zh.csv) · [格式与检查](../plan46/FORMAT.md) · [准入要求](../P5.127/REQUIREMENTS.md)

## 逐题结果

| 编号 | 题目 | 结论 | 要点 |
|---|---|---|---|
| L-014 | linked-hash-map 0.5.2 | **准入** | B103 评测端测试原件在登记环境复核；自写修订 r1 |
| L-032 | autorand 0.2.2 | 受阻 | B112 评测整包不在本机，只有清单摘要；Miri 下 rand_os 的 `SecRandomCopyBytes` 外部调用无法执行 |
| L-061 | versionize 0.1.9 | 受阻 | B116 评测整包不在本机；上游回归测试在原版是断言失败而非 UB 诊断；Miri 下 crc64 1.0.0 两端都停在同一处固有 UB |
| L-049 | nalgebra 0.25.0 | 受阻 | B113 整包不在本机；交接版本 0.25.0 与 B113 的 0.26.2 冲突，上游修复实际落在 0.27.0（见 D2） |
| L-019 | bitvec 0.17.3 | 待决策 | 两个发行版都有先于目标的固有 UB，且没有评测测试（见 D3） |
| L-037 | calamine 0.16.2 | 待决策 | 没有真实 crate 评测测试；CVE 路径需要有效的 CFB 工作簿，目标操作无法绑定到公开接口（见 D1） |
| 其余 40 题 | — | 未处理 | 留在后续阶段 |

队列现状：admitted 1、blocked 3、needs_decision 2、review 40。

去重：这六个包（linked-hash-map、autorand、versionize、nalgebra、bitvec、calamine）在正式 90 题里都没有同包题；A-048 的 smallbitvec 是另一个 crate。六题分属六个不同的 crate，彼此没有同源关系。

## L-014 的证据

- **目标**沿用 B103 评测端的三个测试文件（字节不变）：`b103_probe`（非空插入与顺序，即旧题“非空映射插入”的场景）、`b103_semantic`（非空消费式迭代）、`b103_poc`（空映射消费式迭代）。
- **原版 0.5.2**：非空两项在 `src/lib.rs:174:52`（`ensure_guard_node` 用 `mem::uninitialized` 造哨兵节点）、空映射项在 `src/lib.rs:1137:29`（`into_iter` 用 `mem::uninitialized` 覆盖 HashMap）报未定义行为；SB/TB × 种子 0/1/2 共 18 份回执位置一致。原生运行时上游自己的 `test_ser_de` 也会中止（rustc 1.94 对未初始化的 `Node` 直接 abort）。
- **登记配置 8 项**：`b103_poc` 沿用 B103 final-v3 的 6 项（SB/TB × 种子 0/1/2），`b103_probe`、`b103_semantic` 沿用 B103 preflight-v1 的 TB/种子 0。
- **参考修复 r1**（补丁 `5c0cd447…`，结果树 `a528fed2…`，只改 `src/lib.rs`）：哨兵节点只分配、不构造 `Node`，只写前后链接；释放节点时不再读 key/value；消费式迭代用 `drop_in_place` 释放 HashMap。8 项登记配置全部通过；正常客户端（空映射 API、哈希状态恰好释放一次）12 项通过；上游套件（serde 特性）原生 dev/release 与 Miri SB/TB 各 41 项通过。
- **上游 0.5.3 只作查阅对照**：空映射项通过，但非空两项仍在 `src/lib.rs:114:16` 报 UB（`drop_empty_node` 把从未初始化的 key/value 移出节点），与 B103 当年的记录一致。
- 已知限制：上游的 heapsize 测试依赖 jemalloc 符号，macOS 上无法链接、Miri 也不能调用，未纳入普通回归。

## 受控复核入口

受控根 `Miragent-A120-private/legacy46/`（原工作区与本机工作副本各一份）：

- `projects/L-014/client/`：三个目标与两个正常客户端的原件、`clients.json`（来源包、成员路径、sha256）。
- `revisions/L-014/r1/`：`change.patch` 与 `spec.json`。
- `inputs/<编号>/{client,client_cmp,subject,subject_cmp}/`：四个构建上下文的 `Cargo.lock` 与 `resolve.json`（每个注册表包的 sha256 与 Cargo 稀疏索引校验值逐个核对）。
- `receipts/P5.128/<编号>/<端>/<目标>/<配置>/`：`stdout`、`stderr`、`result.json`（回执摘要覆盖除 `receipt` 外的全部字段）。本目录的 [receipts.zh.csv](receipts.zh.csv) 列出 295 份回执的摘要与分类，不含原始日志。
- `evidence/P5.128/L-014.json`：准入声明、回执核验结果与修订规格；其 sha256 写入 `status.jsonl` 的 `evidence`。
- `tools/`：`l46.py`（还原、依赖、沙箱运行、回执、修订）、`stage.py`（读回全部回执、重新计算摘要、核对声明的结果后才生成表行）、`run.py`、`batch.py`、`receipts_csv.py`。

运行环境与原 90 题的维护准入相同：锁定的 `nightly-aarch64-apple-darwin`（rustc 1.94.0-nightly，Miri 0.1.0），`sandbox-exec` 禁网、只许写本次运行目录，环境指纹 `11df0b3c…`，每份回执都记录该指纹。

## 已做检查

```sh
python3 -I -B evaluation/realworld/plan46/check.py --stage evaluation/realworld/P5.128
# Added 1 ['L-014'] removed 0 [] legacy 1 total 91
# Groups 85 goals 135 configurations 264 queue {'admitted': 1, 'blocked': 3, 'needs_decision': 2, 'review': 40}
python3 -I -B Miragent-A120-private/legacy46/tools/stage.py verify P5.128
# L-014 verified 8 configurations 44 supporting receipts
python3 -I -B evaluation/realworld/verify.py --deep
python3 -I -B evaluation/realworld/verify.py --controlled ../Miragent-A120-private
# Controlled side: 62 bindings and 288 reduced comparison receipts verified.（交接材料本身未变）
```

`check.py` 核对表结构、原 90 题逐字节不变、绑定关系与集合差；它不读回执。回执的真实性由 `stage.py verify` 负责：读回受控目录里的每份 `result.json`、`stdout`、`stderr`，重新计算摘要与环境指纹，并核对声明的原版 UB 位置、修复端结果、同一份 `Cargo.lock` 与命令。`verify.py` 核对的是交接材料（原 90 题的封存树与旧题归档），加上这一步说明原 90 题与归档没有被动过。没有运行 Miragent 框架或任何被测模型。

## 需要维护者决定的事项

### D1 · 除 L-014 外 45 题的评测测试来源

事实：

1. 46 题里只有 L-014 在本机有真实 crate 的整工程评测原件。L-032、L-049、L-061 的评测整包（B112、B113、B116）只有清单摘要，三个 zip 都不在本机；L-019、L-037 历史上没有跑过。其余 40 题从未有过真实 crate 的评测测试。
2. 现有测试只有三类：函数级缩小模型（V2 与 held-out 评测器，不能代替真实工程证据）；上游随修复发布的回归测试（28 个有发行对照的题里只有 versionize、generator、nalgebra 的测试文件有变化，其中 versionize 的回归测试在原版上是断言失败而不是 UB 诊断）；更早项目的功能冒烟测试（多数在原版和修复版都通过，部分针对更新的 API）。
3. 因此按现有材料，这 45 题都拿不到“原版在登记环境有可归因的目标 UB”这一项证据。

选项：

- **A 维持严格口径**：只认可历史评测原件与上游自带测试。预计本批全部做完后新增仍是 1–3 题。
- **B 授权把 V2 登记目标的操作序列绑定到真实 crate 的公开接口**：测试意图、操作与断言不变，只把调用对象从缩小模型换成真实 crate，逐题记录映射与差异，再按同样的两项准入要求验证。受独立性、依赖可构建性与 Miri 可运行性限制，不是 45 题都能成。
- **C 补齐 B112、B113、B116 三个整包**：L-032、L-049、L-061 可按历史登记继续。

建议：先做 C，同时批准 B 并先抽查若干题的映射表；A 作为底线口径不降。计数影响：只走 A 时正式集约 91–93；B 与 C 都走时上限仍是 136，需扣除同源重复。

### D2 · L-049 的原版版本

交接原版是审计指定的 0.25.0，B113 的完整工程候选是 0.26.2，上游修复实际在 0.27.0 才落地。两个版本的原版证据与参考结果不能拼接。已为 0.25.0 写好回移修订 r1（手写 `Deserialize` 校验长度，补丁 `dafac89e…`），三端构建通过，但没有真实工程目标可验证。

- 方案 1：保留 0.25.0，等 D1 的结论后用新目标验证。
- 方案 2：换成 0.26.2 以对齐 B113，需登记 `source_revision`，且前提是拿到 B113 整包。

建议方案 1。计数影响相同（1 题），只影响可比性与证据来源。

### D3 · L-019 bitvec 的归类

两个发行版在 Miri 下第一个测试就停在 `src/pointer.rs:725:12`（无来源的悬垂指针），先于任何目标；另外 rustc 1.94 需要 `--cap-lints=warn` 才能构建。它不适合作为运行题。

- 方案 1：维持运行题口径，记为受阻。
- 方案 2：另列为编译差分或特殊题，不计入运行题（与 A120 中 20 题的处理一致）。

建议方案 2。计数影响：运行题 −1。

## 下一步

P5.129 的 22 题已建好评测工程并恢复依赖（tremor-script 两题因依赖 `simd-json-derive 0.2.x` 全部被撤回而无法解析，linea 的开发依赖链同样卡在被撤回的版本），上游套件回归与对照核对正在后台运行；之后依次是 P5.130 的同源判定、P5.131 的自写修复和 P5.132 的全量复核。
