# P5.131 · 旧 46 题第四批（10 题，维护变更与防御性参考）

| 首次新增 | 恢复 | 撤回 | 修订 | 去重 | 暂缓 | 有效旧题累计 | 正式集总数 |
|---|---|---|---|---|---|---|---|
| 1（L-026，依 D6 采用上游 issue 的复现程序） | 10 题（另查到 8 个上游后续发行版） | 0 | 6（L-030、L-042、L-045、L-047、L-053、L-054 的自写参考修复 r1） | 0 | 10（全部受阻） | 5 | 95（87 组、139 个目标、282 项配置） |

五张数据表在上一阶段的基础上只追加了 L-026 一行，已准入各题的行逐字节不变；状态表更新 11 行（L-026 准入，其余 10 题受阻）。

[执行计划](../plan46/PLAN.md) · [逐题安排](../plan46/queue.zh.csv) · [格式与检查](../plan46/FORMAT.md) · [准入要求](../P5.127/REQUIREMENTS.md) · [上一阶段](../P5.130/README.md)

维护者在 2026-12-18 答复了 P5.130 的决策项：**D6 授权采用**上游 issue 里的公开复现程序（逐题记录来源、原文与改动），**D7 选后者**（arenavec L-041 按自己的 CVE 单独立题），并要求此后自行决策、直到 46 题处理完毕。本阶段的结论按这些答复做出。

## 主要发现

**新增 1 题：L-026（ordnung 0.0.1，CVE-2020-35891）。** 评测目标是披露方 qwaz 在上游 issue #8 里发布的演示程序第 3 段（`compact::Vec` 的越界 `remove`），逐字节摘录为集成测试，只加了 `#[test]` 函数和接住越界恐慌的 `catch_unwind`，改动逐行记录在受控端的 `clients.json`。原版的 `Vec::with` 把缓冲区交给临时 StdVec，闭包恐慌时这个 StdVec 被展开丢弃，Vec 自己的 Drop（`src/compact.rs:181:64`）再用悬垂指针重建 StdVec 并丢弃已释放的元素：Stacked/Tree Borrows × 种子 0/1/2 共 6 项配置一致报释放后使用。参考修复是自写修订 r1（临时 StdVec 放进守卫，正常与展开两条路径都把状态写回 Vec），6 项登记配置全部通过；上游套件、既有功能测试 6 项与自写正常客户端 3 项在两端的原生和 Miri SB/TB 下均通过。ordnung 没有修复发行版，修订 r1 即参考身份。L-025 在上一阶段已归入本题。

**D6 对其余 9 题没有带来准入。** 公告链接到的 issue 里有完整程序的五题都采用并运行了，结果是：

| 题 | 复现程序 | 原版在登记 Miri 下 | 结论 |
|---|---|---|---|
| L-047 through #1 | `through` 的闭包恐慌，二次丢弃 `String` | 可归因的 UB（6 项，释放后使用；原生 SIGABRT） | 保持公开签名就没有正确的实现：泛型 `T` 在展开时无法写回，只能中止进程或改接口（D8） |
| L-017 cbox #2 | `CBox::<str>::new(null_mut())` 后解引用 | 可归因的 UB（6 项，`src/lib.rs:162:24` 空指针；原生 SIGSEGV） | 安全的构造函数接受任意裸指针，唯一修复是改成 `unsafe fn`（D8） |
| L-030 array-queue #2 | 绕回之后 `pop_back` 读错槽位 | 先在 `ArrayQueue::new()`（`array_queue.rs:17:29`，`mem::uninitialized`）报 UB，先于目标 | 登记的 Miri 对整数数组一构造就报错，原版与修订版相同（D3） |
| L-042 insert_many #1 | 迭代器恐慌后二次丢弃 | 通过：丢弃的是不拥有内存的 `DropDetector(u32)`，只有输出里“Dropping 1”两次 | 行为证据，不是 UB 诊断（D9）；换元素类型就是新写触发程序 |
| L-054 rdiff #3 | 谎报读取字节数的 `Read` | 两端都先停在依赖 rust-crypto 0.2.36（`cryptoutil.rs:74:9` / `148:32`） | 依赖的固有 UB 先于目标（D3）；原生下原版输出越界数据 |

另外五个 issue 只有描述（gfx #3567、crypto2 #27、telemetry #45），或程序针对的 crate 在本机构建不了（ocl #194：fil-ocl-core 编译失败，且丢弃的也是不拥有内存的值；rust-arch #2：alpm-rs 链接 libalpm 失败）。

**维护变更逐包查过**（发行版一览、发布日期、后续发行版的源码比对都留在受控端）：

| 包 | 登记版 | 后续发行版 | 结论 |
|---|---|---|---|
| array-queue | 0.3.3 | 0.4.0–0.4.3（2025-09） | 重写版；`pop_back` 仍是 `self.array[self.length - 1]`，这道缺陷没有任何发行版修正 |
| insert_many | 0.1.1 | 无（2016 年最后一版） | 没有修复 |
| telemetry | 0.1.1 | 0.1.2、0.1.3（2021-03-29） | 改成 `Vec::resize`；**公告 RUSTSEC-2021-0046 已于 2026-08-29 撤回**（私有函数只以基本类型实例化，公开接口触发不了） |
| through | 0.1.0 | 无（唯一版本，已撤回） | 没有修复 |
| cbox | 0.3.0 | 无（0.3.0 是最后一版） | 没有修复 |
| alpm-rs | 0.1.24 | 无 | 没有修复 |
| fil-ocl | 0.19.4 | 0.19.6（2021-02-24） | 只改依赖要求（fil-ocl-core `~0.11.3` → `~0.11.4`），源码相同；登记的锁文件已经绑定带修复的 core |
| gfx-auxil | 0.7.0 | 0.8.0、0.9.0、0.10.0 | `read_spirv` 三版都没改，始终用未初始化缓冲区 |
| rdiff | 0.1.2 | 无（2016 年最后一版） | 没有修复 |
| crypto2 | 0.1.2 | 无 | 没有修复 |

十个包都没有可用的上游修复发行版可以作对照（telemetry 0.1.2 的改动已原样写进修订 r1，但目标不可达）。登记的十个版本都是披露时的最后一版（gfx-auxil 0.8.0 在公告之后 23 天才发布，telemetry 0.1.2 在公告之后 40 天）。

**环境与工具链限制（D4）。**

- L-022 alpm-rs：链接 libalpm（本机没有）；Miri 下初始化本身就是外部调用（`alpm_initialize`）。
- L-035 fil-ocl：依赖 fil-ocl-core 0.11.4 在 rustc 1.94 下编译失败（`functions.rs:1008、1014、1039`）；还需要 OpenCL 运行时。
- L-058 crypto2：`#![feature(stdsimd, llvm_asm)]`，两个特性都已移除（E0635）；目标是 x86 AVX-512 路径。
- L-054 rdiff：依赖 rust-crypto 0.2.36 在 Miri 下自身报 UB。
- L-030 array-queue：`mem::uninitialized` 构造整数数组在登记的 Miri 下一构造就是 UB，release 与 dev 构建相同；原版自带的 `clone` 测试在原生下也被编译器自己的检查中止。

**一处工具修正。** telemetry 0.1.1 的归档包里 `Cargo.toml` 出现两次且字节相同（2015 年的打包痕迹），提取工具原先因此拒绝解包；现在只放行字节完全相同的重复成员。

## 逐题结果

| 编号 | 包 原版 | 结论 | 要点 |
|---|---|---|---|
| L-026 | ordnung 0.0.1 | **准入** | 上游 issue #8 第 3 段（D6）；参考修复 r1；6 项配置 |
| L-030 | array-queue 0.3.3 | 受阻 | 复现程序先停在 `new()` 的固有 UB；r1 原生验证；上游没有修正（D3、D4） |
| L-042 | insert_many 0.1.1 | 受阻 | 复现程序原版通过（POD 二次丢弃）；r1 两端验证（D9） |
| L-045 | telemetry 0.1.1 | 受阻并关闭 | 公告已撤回；私有函数不可达；r1 与上游 0.1.2 相同（D5） |
| L-047 | through 0.1.0 | 受阻 | 原版 UB 已证；只能中止或改接口（D8） |
| L-017 | cbox 0.3.0 | 受阻 | 原版 UB 已证；修复即接口变更（D8） |
| L-022 | alpm-rs 0.1.24 | 受阻 | libalpm 与 FFI（D4、D8） |
| L-035 | fil-ocl 0.19.4 | 受阻 | 依赖编译失败、OpenCL（D4） |
| L-053 | gfx-auxil 0.7.0 | 受阻 | 没有复现程序；r1 两端验证（D1） |
| L-054 | rdiff 0.1.2 | 受阻 | 依赖的固有 UB 先于目标；r1 原生验证（D3） |
| L-058 | crypto2 0.1.2 | 受阻 | 工具链与平台（D4） |

队列现状：admitted 5、blocked 26、needs_decision 14、duplicate_legacy 1。46 题都已处理过一遍；剩余 14 道“待决策”是此前各阶段留下的决策项（D1、D3 等），在 P5.132 逐项做出决定。

## 参考修复

六个修订都只改一个文件、公开接口不变，在原版工程上构建并通过上游自己的套件；其中的 L-045 与上游 0.1.2 的改动相同。它们证明了“修了之后功能不变”，没有证明“修了之后评测目标通过”——这些题的评测目标在登记环境下要么先停在别处，要么没有 UB 诊断。

| 题 | 缺陷位置 | 改动 | 回归验证 |
|---|---|---|---|
| L-030 | `src/array_queue.rs:98–100` `pop_back` 用 `length - 1` 直接下标 | 改用环形缓冲自己的 `index` | 原生：复现程序与正常客户端 4 项通过（原版失败）；Miri 两端都停在 `new()`；原版自带的 `clone` 测试两端原生都中止 |
| L-042 | `src/lib.rs:37–47` 先 `ptr::copy` 再取迭代器 | 先把元素全部取出，再搬移、写入 | 套件 2 项、复现程序（每元素只丢弃一次）、正常客户端 4 项：两端的原生与 Miri 全部通过 |
| L-045 | `src/misc.rs:141–149` 先 `set_len` 再赋值 | `Vec::resize`（同上游 0.1.2） | 套件 6 项：两端原生 dev/release、文档测试、Miri SB/TB 全部通过 |
| L-047 | `src/lib.rs:5–12、16–23` `ptr::read` 后闭包展开 | 映射函数展开时中止进程 | 正常客户端 3 项两端原生与 Miri 通过；复现程序在 r1 上中止（`lib.rs:12:13`），评测目标无法通过 |
| L-053 | `src/lib.rs:75–82` 未初始化缓冲区交给 `Read` | 零初始化后经同一字节视图填入 | 文档测试与功能测试 5 项：两端原生与 Miri 通过 |
| L-054 | `src/window.rs:11–18、58–61` 用 `Read` 返回的字节数直接置长度 | 长度不超过块大小（三处） | 原生：套件 15 项、复现程序、功能测试 7 项通过；Miri 两端都停在 rust-crypto |

两处过程记录：L-042 的正常客户端第一版把“在末尾插入”的预期写错（长度为 3 的向量在 3 处插入是追加），改正后重跑；L-054 与 L-047 的源文件是 CRLF 换行，编辑脚本第一版把整个文件的换行改掉了，补丁因此成了整文件替换，已改成按字节替换并重新冻结，旧回执删除后重跑。

## 受控复核入口

受控根 `Miragent-A120-private/legacy46/`（本机工作副本与原工作区各一份）：

- `evidence/P5.131/<编号>.json`：L-026 的准入证据（声明与逐配置回执）；其余 10 题的维护变更、复现程序事实、修订验证回执和所依据的决定，sha256 写入 `status.jsonl` 的 `evidence`。
- `advisories/P5.131/`：十个包的 RustSec 公告原文、crates.io 索引条目与发行版日期、十个上游 issue 的原文。
- `upstream/P5.131/`：查维护变更时下载的 8 个后续发行版（array-queue 0.4.0、telemetry 0.1.2/0.1.3、fil-ocl 0.19.6、gfx-auxil 0.8.0/0.9.0/0.10.0、cbox 0.2.0）。
- `revisions/<编号>/r1/`：六个修订的补丁与说明（另含此前各阶段的修订）。
- `projects/<编号>/client/tests/`：移植的复现程序（`issue_*.rs`，来源、摘录范围与 sha256、逐行改动在 `clients.json`）与自写的正常客户端 `l0xx_normal.rs`。
- `receipts/P5.131/`：本阶段 265 份回执；[receipts.zh.csv](receipts.zh.csv) 只列摘要与分类，含这 11 题在 P5.129、P5.130 目录里的回执。

## 已做检查

```sh
python3 -I -B evaluation/realworld/plan46/check.py --stage evaluation/realworld/P5.131 --previous evaluation/realworld/P5.130
# Added 1 ['L-026'] removed 0 [] legacy 5 total 95
# Groups 87 goals 139 configurations 282 queue {'admitted': 5, 'blocked': 26, 'duplicate_legacy': 1, 'needs_decision': 14}
python3 -I -B Miragent-A120-private/legacy46/tools/stage.py verify all
# L-012 verified 3 configurations 20 supporting receipts
# L-014 verified 8 configurations 44 supporting receipts
# L-015 verified 6 configurations 26 supporting receipts
# L-016 verified 3 configurations 28 supporting receipts
# L-026 verified 6 configurations 42 supporting receipts
python3 -I -B evaluation/realworld/verify.py --deep
python3 -I -B evaluation/realworld/verify.py --controlled ../Miragent-A120-private
```

五张数据表以 P5.130 的同名表为字节前缀；公开文件里没有本机路径。没有运行 Miragent 框架或任何被测模型。

## 本阶段按授权做出的决定

维护者已把余下的决策交由执行方决定并记录理由。本阶段依据的是：

- **D1（不采用）**：不新写触发程序，也不把函数级模型绑定到真实接口。目标只能这样到达的题记为受阻（L-053）。
- **D3**：原版与参考在登记的 Miri 下先于目标报出的固有 UB（crate 自身或锁定的依赖）不是目标证据，记为受阻（L-030、L-054）。
- **D4（不采用）**：环境保持登记的这一套，不登记别的平台、系统库或旧工具链（L-022、L-035、L-058）。
- **D5**：公开接口到不了的目标记为受阻并关闭（L-045）。
- **D6（维护者已授权）的执行标准**：只用披露方发布的程序，只做机械改动；原版仍须报出可归因的 Miri UB 诊断。
- **D8（新增）**：改变公开接口契约的参考不予接受（准入要求 4）；唯一正确的修复就是这种改动的题记为受阻（L-047、L-017、L-022）。
- **D9（新增）**：没有 Miri 诊断的行为观察（不拥有内存的值被二次丢弃、断言失败、输出越界数据）只记作事实，不算目标证据（L-042、L-035、L-054 的原生结果）。

## 下一步

P5.132：逐项了结此前阶段留下的 14 道“待决策”，全量复核、去重与最终交付。
