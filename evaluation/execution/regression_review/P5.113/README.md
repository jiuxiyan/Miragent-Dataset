# P5.113 · A-029 参考实现修订（r2）

2026-12-17 · 按 [P5.111 独立复核](../P5.111-review/README.md) 修订 A-029（capnp 0.23.1）的参考实现并重新受控验证。**正式仍为 90 题、待办 20 题，本版不增加任何准入数量：A-029 自 P5.110 起已是正式题，修订只是更换所选参考实现。** A-029 恢复建议冻结，建议冻结由 87 题变为 88 题；A-033、A-036 仍待 P5.114、P5.115 修订。P5.112 及更早的冻结文件没有改动。

[正式 90 题](formal.jsonl) · [待办 20 题](pending.jsonl) · [逐绑定链接表](links.jsonl) · [普通对照表](controls.jsonl) · [回执索引](receipts.jsonl) · [变更清单](changes.zh.csv) · [补充程序运行表](supplementary.jsonl) · [统计](summary.json) · [110 题台账](ledger.zh.csv) · [校验器](verify.py)

修订文件：[A-029-r2.patch](maintainer/A-029-r2.patch)（`src/constant.rs`、`src/private/layout.rs`、`src/schema.rs`，+280/−29）· [A-029-r2.json](maintainer/A-029-r2.json) · [补充程序源码](supplementary/constant_bounds.rs)

## 复核意见与修订内容

复核意见：r1 只在 `get()` 时用有界读取器校验一次，随后返回不受检查的读取器，返回后的字段读取没有被覆盖。本版的对照运行印证了这一点：补充程序的第一个畸形用例在 r1 上触发 Miri 未定义行为。

r2 的改动：

| 位置 | 内容 |
|---|---|
| `constant::Reader::get()` | 为每个 `'static` words 登记一个只覆盖这些 words 的单段 arena，返回的读取器始终经过它。字段、嵌套指针、列表元素、`total_size()` 与复制到 builder 都在读取时检查。登记表为进程级定长静态表（标准库下 65536 项，no_std 下 1024 项），无锁、不分配，按地址与长度散列探测；条目一经登记不再释放。 |
| `wire_helpers::follow_fars`（读取侧） | far 落点与 double-far 的第二跳先经 arena 的 `check_offset` 解析，再做指针运算。原实现先运算后检查，落点越界时在 Miri 下是未定义行为。 |
| `wire_helpers::read_list_pointer` | 内联复合列表先检查标签字，再跨过它；目标正好在段尾时原顺序的 `ptr.add(8)` 越界。 |
| `schema::StructSchema::new`、`EnumSchema::new` | 改走同一个有界常量读取器，不再使用 `get_root_unchecked`。 |

保留不变：`constant::Reader` 的公开字段与结构体字面量构造方式、不设遍历上限（常量是静态数据）。有一处行为变化需要说明：嵌套上限改为沿用 `message::Reader` 的默认值 64，畸形常量的自引用 far 指针不会无限递归；深于 64 层的常量现在返回错误，同样的数据按默认选项作为消息读取也会被拒绝。

已知限制：`bounds_check` 以 `usize` 计长度的既有写法未改动，16 位目标上的截断与原库相同；登记表用尽时 `get()` 返回错误；crate 自带测试依赖未入库的 quickcheck，未运行；无指针原子操作的目标未安装，对应的 `cells` 分支只在主机上反转 cfg 做了编译检查（默认、no_std、no_std+alloc、sync_reader、unaligned、alloc+sync_reader 六种特性组合均通过编译）。

## 证据

| 证据 | 结果 |
|---|---|
| 原始目标 `constant_reader_evil_text` | r2 构建通过；SB、TB 两项受控运行通过（退出码 0）。 |
| 普通功能回归（冻结客户端） | dev、release 的原生与 Miri 输出均与期望一致。该客户端不读取常量，常量读取由下面的补充程序覆盖。 |
| 补充程序，r2 | SB、TB 的 debug、release 与原生共 5 次运行，40 项检查全部通过，输出逐字节一致。 |
| 补充程序，r1 与原版库 | 各 1 次 SB debug 运行，均在第一个畸形用例上触发 Miri 未定义行为。 |

补充程序是维护者编写的输入，不是原始测试，不计入准入证据。它分两组：11 项合法常量（文本、数据、基本列表、结构体、同类型两个常量、同段 far、double-far、结构体与枚举的 schema 内省、8 线程首次登记竞争、100 个不同常量），以及 24 项畸形常量：指针越出 words 之前或之后、长度越界、缺少 NUL、未知段、far 落点远越界或正好越界、double-far 指向其他段或第二跳越界、根结构体与根列表越界、两层嵌套中只有内层文本越界、类型不符、原始恶意输入、空切片、截断别名、列表标签正好在末尾、`total_size()` 与复制读取、畸形 schema 节点。每次运行都有受控回执，输出摘要记入 [supplementary.jsonl](supplementary.jsonl)。

r1 的两份运行回执、一份构建回执和两份普通回归回执保留为历史记录（`link_history`、`ordinary.history`），逐项原值、现值与原因见 [changes.jsonl](changes.jsonl)。

## 统计

全部数字由 [links.jsonl](links.jsonl) 重新计算，隔离组按集合求并。相对 P5.112 只有建议冻结一行的变化。

| 范围 | 题数 | 隔离组 | 目标 | 配置 |
|---|---:|---:|---:|---:|
| 正式 | 90 | 84 | 132 | 256 |
| 待办 | 20 | 20 | 34 | 59 |
| 合计 | 110 | 102 | 166 | 315 |
| 建议冻结 | 88 | 82 | 129 | 251 |

准入阶段归属不变（P5.95 76 题、P5.109 9 题、P5.110 5 题）；A-029 另记 `reverified: P5.113`。

## 如何核对

```sh
python3 -I -B evaluation/execution/regression_review/P5.113/verify.py
python3 -I -B evaluation/execution/regression_review/P5.113/verify.py --controlled ../Miragent-A120-private
python3 -I -B evaluation/execution/regression_review/P5.113/verify.py --self-test
```

不带参数时只做公开索引比对：除 A-029 外的正式记录、待办记录、候选索引、链接行与普通对照必须与 P5.112 逐字节相同；A-029 的记录对照 P5.112 前身、本目录发布的补丁与规格、本阶段配置记录和变更清单。带 `--controlled` 时另读取 292 份受控回执，核对输出摘要、修订、源码树、构建链和结论，包括 7 次补充程序运行，不重新运行原题。

`--self-test` 把本目录和冻结输入复制到临时目录，对副本施加十二类错误并要求全部被拒绝：同题跨修订构建错配、重复绑定、漏配、失效路径、错误汇总、运行回执互换、未声明的变化、索引修订错误、回执用途改动未声明、补充程序对照结果改写、冻结数量错误、文件改动未重新封存。公开校验通过不能代替受控核对。
