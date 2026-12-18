# P5.130 · 旧 46 题第三批（8 题，同源关系）

| 首次新增 | 恢复 | 撤回 | 修订 | 去重 | 暂缓 | 有效旧题累计 | 正式集总数 |
|---|---|---|---|---|---|---|---|
| 0 | 8 题（4 个包的原版工程与依赖锁，另查到 1 个上游修复发行版 arr 0.6.1） | 0 | 5（L-026、L-040、L-041、L-021、L-020 的自写参考修复 r1） | 1（L-025 归入 L-026） | 7（受阻 4、待决策 3） | 4 | 94（86 组、138 个目标、276 项配置） |

五张数据表与上一阶段逐字节相同，只更新了 8 行状态。上一阶段的各题状态不变。

[执行计划](../plan46/PLAN.md) · [逐题安排](../plan46/queue.zh.csv) · [格式与检查](../plan46/FORMAT.md) · [准入要求](../P5.127/REQUIREMENTS.md) · [上一阶段](../P5.129/README.md)

## 主要发现

**这一批没有题能准入，原因是同一件事：没有任何已登记、已授权的测试在真实 crate 上触发目标。** 能做的两件事都做了：同源关系逐对判定，以及给独立缺陷写出并通过回归验证的参考修复。

**四个包都没有修复发行版。** RustSec 公告的修复版本列表都是空的；上游仓库的主分支在漏洞披露后也没有修复提交（最近一次推送：ordnung 2020-05、ozone 2017-09、arenavec 2021-01）。唯一的例外是 arr：维护者在 issue 里回应后的第二天发布了 0.6.1，修掉了索引越界与 `new_from_template` 的未初始化丢弃，RustSec 的列表没有更新。发行版一览与公告原文都留存在受控端。

**同源判定。** 判定依据是旧审计登记的函数级模型（源码与测试逐字比对）、公告原文、真实 crate 的代码：

| 对 | 登记目标 | 真实缺陷 | 结论 |
|---|---|---|---|
| L-025 / L-026 ordnung | 同一个模型：`test_remove_panic_double_free`，同一操作、同一必要修改 | CVE-2020-35891 是 `remove()` 双重释放；CVE-2020-35890 是容量截断到 32 位 | 按登记目标只能计一题：**L-026 主编号，L-025 归入 L-026** |
| L-040 / L-041 arenavec | 同一个模型：`test_resize_with_panic_drops_uninit` | CVE-2021-29930 是 `Slice::new` 丢弃未初始化元素；CVE-2021-29931 是收缩路径的二次丢弃 | 按登记目标只能计一题；两个 CVE 在真实 crate 上是独立缺陷，去向见 D7 |
| L-020 / L-021 ozone | 两个模型（无检查的缓冲区索引；移除时读未初始化槽位） | 与模型对应的两个不同位置 | **独立**，都受阻 |
| L-023 / L-024 arr | 两个模型（无检查的索引；模板构造的未初始化丢弃） | 两个不同位置，0.6.1 都修了 | **独立**，都受阻于工具链 |

**旧审计的函数级模型有一半与真实代码对不上。** 忠实的三个：ordnung 的 `remove`、ozone 的缓冲区索引、arr 的索引。不忠实的三个：arenavec 两题的模型都是“`resize_with` 先置长度”，而真实代码先写元素再改长度，登记的操作序列在真实 crate 上没有 UB；arr L-024 的模型是“clone 恐慌后丢弃未初始化元素”，真实代码是赋值时丢弃槽位里未初始化的旧值。所以即使授权按登记的操作序列绑定真实接口（D1-B），这三题也得不到原版 UB 证据，必须按真实缺陷重新定义目标。

**上游 issue 里有真实 crate 上的复现程序，本阶段没有采用。** 公告链接到的三个 issue 都带完整程序：ordnung #8 第 3 段（越界 `remove`）、arenavec #1（`resize` 收缩时 `Drop` 恐慌，同一对象丢弃两次，并给出修法）、arr #1 第 2、3 段。它们不是已登记的测试，按 REQUIREMENTS 不能直接使用；是否采用见 D6。arenavec issue 建议的修法与本阶段自写的两个修订一致。

**两处新的环境限制。**

- ozone 把元素放在 mmap 里，memmap 0.5.2 建匿名可写映射用的标志不是 `MAP_PRIVATE|MAP_ANONYMOUS`，Miri 不支持，任何 Miri 配置都建不出表（套件与客户端都停在 `memmap-0.5.2/src/unix.rs:89`）。原生下套件需要 `--cap-lints=warn`（`src/table/btree.rs:1226:23` 的溢出字面量在 rustc 1.94 下是错误）。
- arr 0.6.0 与 0.6.1 的 `lib.rs:33` 都有 `#![feature(const_generics)]`，该特性在 Rust 1.56 被移除，rustc 1.94 报 E0557，两端都构建不了。

另外确认了两道题的目标在公开接口上不可达：ozone 的 `lib.rs` 只导出四个类型别名，缓冲区的索引只在 crate 内部按容量掩码使用；`remove_entry`、`remove`、`into_key` 挂在私有的 `Entry` 枚举上，crate 外只能调用 `entry().or_insert()` 一类方法。

## 逐题结果

| 编号 | 包 原版 | 结论 | 要点 |
|---|---|---|---|
| L-026 | ordnung 0.0.1 | 待决策 | 主编号；参考修复 r1 就绪；缺真实 crate 上的评测目标（D1、D6） |
| L-025 | ordnung 0.0.1 | **归入 L-026** | 登记目标与 L-026 相同；自己的 CVE 需要 4 GiB 分配或 32 位平台 |
| L-040 | arenavec 0.1.1 | 待决策 | 登记模型与 L-041 相同且与真实代码不符；真实缺陷 `Slice::new` 没有复现程序；r1 就绪 |
| L-041 | arenavec 0.1.1 | 待决策 | 登记模型与 L-040 相同；真实缺陷独立，上游 issue 有复现程序；r1 就绪（D7） |
| L-020 | ozone 0.1.0 | 受阻 | 目标不可达；Miri 不支持其 mmap 标志（D4、D5） |
| L-021 | ozone 0.1.0 | 受阻 | 同上（D4、D5） |
| L-023 | arr 0.6.0 | 受阻 | 上游修复版 0.6.1；两端都需要 2020 年的 nightly（D4） |
| L-024 | arr 0.6.0 | 受阻 | 同上；登记模型与真实代码不符 |

队列现状：admitted 4、blocked 16、needs_decision 15、duplicate_legacy 1、review 10。已处理 36/46，剩余 10 题都在 P5.131。

## 参考修复

五个修订都只改一个文件，公开接口不变，在原版工程上构建并通过上游自己的套件；自写的正常客户端在原版与修订版上结果相同。它们证明了“修了之后功能不变”，没有证明“修了之后 UB 消失”：那需要触发程序，本阶段没有授权的来源。

| 题 | 缺陷位置 | 改动 | 回归验证 |
|---|---|---|---|
| L-026 | `src/compact.rs:144–156` `Vec::with`：闭包恐慌时临时 StdVec 被展开丢弃，Vec 的 Drop 再次释放 | 临时 StdVec 放进守卫，正常与展开两条路径都把状态写回 Vec | 套件原生 dev/release/文档测试与 Miri SB/TB 两端通过；既有功能测试 6 项、正常客户端 3 项在两端的原生与 Miri 下通过 |
| L-040 | `src/common.rs:75–89` `Slice::new` 先置长度 | 每写完一个元素才把长度加一 | 套件两端通过（原生 22、Miri 18）；正常客户端 4 项两端原生与 Miri 通过 |
| L-041 | `src/common.rs:290–300、376–382、418–471` 收缩路径先丢弃再改长度 | 先改长度再丢弃尾部，`Drop` 恐慌时泄漏而不是二次丢弃 | 同上；正常客户端 3 项含逐次丢弃计数 |
| L-021 | `src/map.rs:94–126、388–390` 移除时造未初始化临时值，复用槽位时丢弃旧内容 | `ptr::read` 移出，`construct` 用 `ptr::write` | 套件原生两端通过（18 项）；正常客户端 4 项原生两端通过；Miri 不可用 |
| L-020 | `src/buffer.rs:38–64、125–151` 四个 `Index`/`IndexMut` 不做边界检查 | 先按映射大小做边界检查，越界时恐慌 | 套件原生两端通过（18 项）；正常客户端 3 项原生两端通过；Miri 不可用 |

L-026 的修订头两版在 Miri 下自己引入了未定义行为，都是回写时的借用顺序问题：一版在算出新指针之后才重新借用 `*self`，另一版在闭包运行前就取好了指向临时 StdVec 的裸指针。现在的做法是临时 StdVec 放在守卫里，只通过闭包运行前取好的地址写回 Vec。前两版的回执已删除。

修订版两个 `Miri 不可用` 的题只有原生证据。四个 arenavec、ozone 任务的既有功能测试是函数级模型的测试文件，对真实 crate 编译失败（引用的类型与签名在真实 crate 里不存在），两端的回执如实保留。

## 受控复核入口

受控根 `Miragent-A120-private/legacy46/`（本机工作副本与原工作区各一份）：

- `evidence/P5.130/<编号>.json`：同源判定与修订验证的完整事实，含函数级模型源码与测试的 sha256、公告原文与 issue 的留存件、逐配置回执摘要；sha256 写入 `status.jsonl` 的 `evidence`。
- `advisories/P5.130/`：RustSec 公告原文、GHSA 记录、crates.io 索引条目、三个上游 issue 的原文。
- `revisions/<编号>/r1/`：五个修订的补丁与说明。
- `upstream/arr-0.6.1.crate`、`upstream/L-023.diff`、`upstream/L-024.diff`：查到的上游修复发行版及其与 0.6.0 的差异（未锁定为对照，两端都构建不了）。
- `projects/<编号>/client/tests/l0xx_normal.rs`：自写的正常客户端。
- `receipts/P5.130/`：本阶段回执；[receipts.zh.csv](receipts.zh.csv) 只列摘要与分类，含这 8 题在上一阶段目录里的第一轮回执。

## 已做检查

```sh
python3 -I -B evaluation/realworld/plan46/check.py --stage evaluation/realworld/P5.130 --previous evaluation/realworld/P5.129
# Added 0 [] removed 0 [] legacy 4 total 94
# Groups 86 goals 138 configurations 276 queue {'admitted': 4, 'blocked': 16, 'duplicate_legacy': 1, 'needs_decision': 15, 'review': 10}
python3 -I -B Miragent-A120-private/legacy46/tools/stage.py verify all
# L-012 verified 3 configurations 20 supporting receipts
# L-014 verified 8 configurations 44 supporting receipts
# L-015 verified 6 configurations 26 supporting receipts
# L-016 verified 3 configurations 28 supporting receipts
python3 -I -B evaluation/realworld/verify.py --deep
python3 -I -B evaluation/realworld/verify.py --controlled ../Miragent-A120-private
```

没有运行 Miragent 框架或任何被测模型。

## 需要维护者决定的事项

### D1 · 评测目标的来源（更新）

仍未答复。本阶段确认：按登记的函数级操作序列绑定真实接口（选项 B）对 arenavec 两题和 arr L-024 无效，因为登记的序列在真实代码上不产生 UB。P5.131 的 10 题同样没有发行对照和上游测试。

### D6 · 上游 issue 里的复现程序能否用作评测目标（新增）

事实：ordnung #8、arenavec #1、arr #1 里有真实 crate 上的完整复现程序，作者是披露方，可追溯，不是本项目生成的；它们不是已登记的测试。

- A 不采用。L-026、L-041 继续待决策，正式集停在 94。
- B 授权采用（逐题记录来源、原文与改动）。立即可做的是 **L-026**（`remove` 双重释放，修复 r1 就绪）和 **L-041**（`resize` 二次丢弃，修复 r1 就绪）：上限 +2。L-023、L-024 还受工具链限制（D4）；L-040 的 `Slice::new` 没有复现程序。

建议 B：这是不新写触发程序的前提下，唯一能把这几道题从“修复就绪”推进到“可评测”的来源。计数影响：+2（L-041 单独立题，见 D7）。

### D7 · arenavec 两题的去向（新增）

L-040 与 L-041 的登记目标相同，CVE 各指一个真实缺陷。

- A 按登记目标计一题：L-041 并入 L-040，旧集可计题数 −1。L-040 自己的真实缺陷没有复现程序，实际上还是待决策。
- B 若 D6 选 B：L-041 按自己的 CVE（上游有复现程序）单独立题，L-040 保留为待决策。

建议 B；D6 选 A 时只能选 A。

### D4 · 平台与工具链（更新）

在 P5.129 的 8 题之外新增 4 题：

| 题 | 限制 |
|---|---|
| L-020、L-021 ozone 0.1.0 | Miri 不支持 memmap 0.5.2 的 mmap 标志 |
| L-023、L-024 arr 0.6.0 / 0.6.1 | `#![feature(const_generics)]` 在 rustc 1.56 起移除，需要 2020 年的 nightly |

ozone 两题另有目标不可达的问题（见 D5），扩大环境也解决不了。

### D5 · 目标在公开接口上不可达（更新）

新增 L-020、L-021：建议记为受阻并关闭。

## 下一步

P5.131 的 10 题逐题自写防御性修复并验证回归；之后 P5.132 全量复核与交付。
