# P5.114 · A-033 参考实现修订（r3）

2026-12-17 · 按 [P5.111 独立复核](../P5.111-review/README.md) 修订 A-033（fast-able 1.13.6）的参考实现并重新受控验证。**正式仍为 90 题、待办 20 题，本版不增加任何准入数量：A-033 自 P5.110 起已是正式题，修订只是更换所选参考实现。** A-033 恢复建议冻结，建议冻结由 88 题变为 89 题；A-036 仍待 P5.115 修订。P5.113 及更早的冻结文件没有改动。

[正式 90 题](formal.jsonl) · [待办 20 题](pending.jsonl) · [逐绑定链接表](links.jsonl) · [普通对照表](controls.jsonl) · [回执索引](receipts.jsonl) · [变更清单](changes.zh.csv) · [补充程序运行表](supplementary.jsonl) · [统计](summary.json) · [110 题台账](ledger.zh.csv) · [校验器](verify.py)

修订文件：[A-033-r3.patch](maintainer/A-033-r3.patch)（`src/cache.rs`、`src/fast_thread_pool/pool.rs`、`src/vec.rs`，+114/−359）· [A-033-r3.json](maintainer/A-033-r3.json) · 补充程序源码：[fastable_checks.rs](supplementary/fastable_checks.rs)、[fastable_pool_checks.rs](supplementary/fastable_pool_checks.rs)

## 复核意见与修订内容

复核意见：r2 的 `spawn_fast` 在可选的 `thread_dispatch` 分支里，把“已记忆的快速线程槽位不存在”当成“负载低于阈值”而沿用该槽位，随后又要求槽位存在，结果是 panic；默认分支对已经失效的已记忆槽位同样如此。迭代器在整个生命周期内持有读锁，一个存活的迭代器会让写入者一直等待。

r3 的改动：

| 位置 | 内容 |
|---|---|
| `fast_thread_pool/pool.rs` `spawn_fast` | 已记忆的槽位只有在仍然存在时才沿用；启用 `thread_dispatch` 时还要求该线程的排队任务数低于 1000。其它情况走原有的回退选择（重新挑选任务最少的线程并记住结果）。回退得到的下标总在现有线程范围内；线程数组在调度中途被外部清空时以 panic 结束，不越界访问。 |
| `vec.rs` `Iter` | 迭代器不再借用切片：按创建时的长度逐个取元素，每个元素是单独的读守卫；两个元素之间不持锁，写入者可以在迭代进行时推进；期间被移除的元素使迭代提前结束。`size_hint` 返回剩余上界。 |
| `cache.rs` 与 `vec.rs` 的其余部分 | 与 r2 相同：`SyncVec` 的存储由 `parking_lot::RwLock` 保护，所有访问经守卫；`CachePackage::next()` 返回对象本身。 |

### 接口变化（相对原库）

- `SyncVec::get`、`get_uncheck` 返回 `Option<ReadGuard>`（原为 `Option<&V>` 与 `&V`）。`get_uncheck` 的名称为源码兼容而保留，访问始终受检，缺失元素返回 `None`。
- `get_mut`、`push_return` 同样返回守卫（原为自带的结构体与 `&V`）；`dirty_ref` 返回读守卫（原为 `&Vec<V>`）。
- `iter` 的元素是读守卫（原为 `&V`），按创建时的长度迭代，`size_hint` 给出上界。`iter_mut` 改为接收 `&mut self` 并返回 `std::slice::IterMut`，原 `IterMut` 类型移除。
- 不再实现 `Index<usize>`：以 `&V` 为返回值的下标访问无法与锁保护并存。
- `SyncVec` 始终使用 `parking_lot` 的读写锁，`std_lock`、`reentrant_lock` 两个特性不再影响它。`sync_vec!` 宏指向 `crate::vec::SyncVec`，原路径 `crate::sync` 在 1.13.6 中并不存在。
- `CachePackage::next()` 返回 `T`（原为 `&T`），`T` 增加 `Send` 约束。原实现把引用借自可被工作线程推动重建的数组；现在由工作线程交付对象本身，暂无现成对象时就地构造。
- 守卫存活期间通过同一句柄写入会等待守卫释放；持有读守卫的线程自己再写入会死锁，调用方须先释放守卫。

### 已知限制

- 线程池在 Miri 下无法运行：`init()` 删除绑核文件，建池要查询核心数，隔离环境不支持这些操作。调度分支只在原生运行下核对；Miri 下的一次运行因 `unlink` 不可用结束，回执保留并记为环境错误，不计入通过。
- `SyncVec` 改用 `parking_lot` 的读写锁。锁发生争用时，Miri 对 `parking_lot_core` 0.9.12 等待队列里的整数到指针转换给出“可能漏检”警告。该警告来自依赖库，不是未定义行为报告；原库的 `map_hash`、`map_btree` 同样使用 `parking_lot`。
- 线程池的快速线程数组在运行期间只增不减。
- 特性组合只做了编译检查（原生 `cargo check`，检查程序按修订后的接口编写）。默认、`thread_dispatch`、`deal_physical_cpu`、`deal_physical_cpu` 与 `thread_dispatch` 的组合、单独启用 `reentrant_lock`、`reentrant_lock` 与 `thread_dispatch` 的组合，六种在 r3 下全部通过。在默认特性上再启用 `reentrant_lock`、或不启用任何锁特性时，原库与 r3 都在 `map_hash.rs` 编译失败，属既有问题，不在本题范围。`async` 特性所需的 `futures-sink` 不在离线依赖集中，未能检查。原库通不过这份检查程序，原因是上面列出的接口差异。
- `StockPool` 等其他模块的既有问题不在本题范围内，未改动。

## 证据

| 证据 | 结果 |
|---|---|
| 原始目标 `oob_get_uncheck` | r3 构建通过；debug 配置的受控运行通过（退出码 0）。 |
| 普通功能回归（冻结客户端） | dev、release 的原生与 Miri（SB、TB）输出均与期望一致。 |
| `fastable_checks`，r3，默认特性 | SB、TB 的 debug 与 release，以及原生，共 5 次运行，28 项检查全部通过；Miri 四次输出逐字节相同，原生输出与 `thread_dispatch` 下的原生输出相同。 |
| `fastable_checks`，r3，`thread_dispatch` | SB debug 与原生各 1 次，28 项检查全部通过，输出分别与默认特性下的 Miri 输出、原生输出相同。 |
| `fastable_pool_checks`，r3 | 默认特性与 `thread_dispatch` 各 1 次原生运行，8 项检查全部通过，两次输出相同；Miri 下 1 次运行因环境不支持结束。 |
| 对照，r2 | `fastable_pool_checks` 在默认与 `thread_dispatch` 下各 1 次原生运行，均以 panic 结束；`fastable_checks` 1 次原生运行，`size_hint` 与“存活的迭代器不阻塞写入者”两项失败。 |

补充程序是维护者编写的输入，不是原始测试，不计入准入证据。`fastable_checks` 有 28 项：25 项合法使用（`SyncVec` 的构造、读取、`dirty_ref` 视图、`to_vec`、`contains`、相等与克隆、Debug、宏、增删、写守卫、清空、独占方法、消费迭代、元素寿命长于迭代器、`size_hint`、守卫读取后释放再写入、迭代进行时写入者可以推进、8 线程并发压入与查找，`CachePackage` 交付完整对象），以及 3 项缺失下标（越界、空向量上的 `get_uncheck`，`get`、`get_mut`、`remove` 越界）。`fastable_pool_checks` 有 8 项：建池，`spawn`、`spawn_fast`、`spawn_is_fast` 的首次与重复提交，已记忆槽位存在，已记忆槽位失效时回退，回退后记住的槽位存在，槽位过载时不丢任务，正常的已记忆槽位被沿用。每次运行都有受控回执，输出摘要记入 [supplementary.jsonl](supplementary.jsonl)。

r2 的运行回执、构建回执和两份普通回归回执保留为历史记录（`link_history`、`ordinary.history`），逐项原值、现值与原因见 [changes.jsonl](changes.jsonl)。

## 统计

全部数字由 [links.jsonl](links.jsonl) 重新计算，隔离组按集合求并。相对 P5.113 只有建议冻结一行的变化。

| 范围 | 题数 | 隔离组 | 目标 | 配置 |
|---|---:|---:|---:|---:|
| 正式 | 90 | 84 | 132 | 256 |
| 待办 | 20 | 20 | 34 | 59 |
| 合计 | 110 | 102 | 166 | 315 |
| 建议冻结 | 89 | 83 | 130 | 252 |

准入阶段归属不变（P5.95 76 题、P5.109 9 题、P5.110 5 题）；A-029 另记 `reverified: P5.113`，A-033 另记 `reverified: P5.114`。两题都是恢复确认，不计新增。建议冻结中暂缓的只剩 A-036（P5.115）。

## 如何核对

```sh
python3 -I -B evaluation/execution/regression_review/P5.114/verify.py
python3 -I -B evaluation/execution/regression_review/P5.114/verify.py --controlled ../Miragent-A120-private
python3 -I -B evaluation/execution/regression_review/P5.114/verify.py --self-test
```

不带参数时只做公开索引比对：除 A-033 外的正式记录、待办记录、候选索引、链接行与普通对照必须与 P5.113 逐字节相同；A-033 的记录对照 P5.113 前身、本目录发布的补丁与规格、本阶段配置记录和变更清单；P5.113 恢复的 A-029 按 P5.113 的发布记录核对。带 `--controlled` 时另读取 309 份受控回执，核对输出摘要、修订、源码树、构建链和结论，包括本阶段的 13 次补充程序运行和 P5.113 的 7 次，不重新运行原题。

`--self-test` 把本目录和冻结输入复制到临时目录，对副本施加十三类错误并要求全部被拒绝：同题跨修订构建错配、重复绑定、漏配、失效路径、错误汇总、沿用旧修订运行回执、未声明的变化、索引修订错误、回执用途改动未声明、补充程序对照结果改写、冻结数量错误、文件改动未重新封存、补充程序配置缺失。公开校验通过不能代替受控核对。
