# P5.129 · 旧 46 题第二批（22 题）

| 首次新增 | 恢复 | 撤回 | 修订 | 去重 | 暂缓 | 有效旧题累计 | 正式集总数 |
|---|---|---|---|---|---|---|---|
| 3（L-012、L-015、L-016） | 22 题：19 个原版归档、19 个发行对照归档、88 个构建上下文 | 0 | 0（三题都以发行对照为参考修复） | 0 | 19（受阻 9、待决策 10） | 4 | 94（86 组、138 个目标、276 项配置） |

原 90 题与 L-014 的各行逐字节不变，只在其后追加三题。上一阶段的 6 题状态不变。

[执行计划](../plan46/PLAN.md) · [逐题安排](../plan46/queue.zh.csv) · [格式与检查](../plan46/FORMAT.md) · [准入要求](../P5.127/REQUIREMENTS.md) · [上一阶段](../P5.128/README.md)

## 主要发现

**上游随修复新增的回归测试，是严格口径下仅剩的可用测试来源。** P5.128 只查了 `tests/` 目录，漏掉了写在 `src/` 单元测试模块里的回归测试。本阶段把 28 个有发行对照的题的修复差异全部重新扫了一遍（`legacy46/upstream/<编号>.diff`），修复发行版带新增测试的有 12 题：本批 9 题，上一批 3 题（calamine、nalgebra、versionize）。逐题结果：

| 情况 | 题目 | 结果 |
|---|---|---|
| 原版在 Miri 下报可归因的 UB，修复版通过 | L-012、L-015、L-016 | **准入** |
| 原版与修复版都先停在同一处固有 UB | L-006、L-008（smallvec 0.6.9 的 `SmallVec::new()`） | 待决策（D3） |
| 回归测试用的是 crate 私有项，无法不改写地移植 | L-009（私有类型 `Buffer`）、L-001（私有函数，且只是断言） | 受阻 |
| 回归测试无法在登记平台运行 | L-010（只支持 x86_64） | 受阻（D4） |
| 修复版重写了全部测试文件，找不到两端相同的测试 | L-038 | 待决策 |
| 上一批：原版上是断言失败而不是 UB 诊断 | L-061 | 受阻 |
| 上一批：修复落在别的版本线，且没有整工程评测 | L-037（calamine）、L-049（nalgebra） | 受阻，P5.132 回查 |

移植的做法：修复发行版里的单元测试模块按行号范围逐字节复制为集成测试文件，只加一段来源说明和替代 `use super::*` 的 `use` 行；行号范围、原文件与摘录的 sha256、新增的每一行都记在 `clients.json`，生成表之前由 `stage.py verify` 重新读回比对。没有为任何一题新写触发程序。

## 逐题结果

| 编号 | 包 原版→对照 | 结论 | 要点 |
|---|---|---|---|
| L-012 | string-interner 0.7.0→0.7.1 | **准入** | 上游回归测试 `no_use_after_free`；3 项 TB 配置 |
| L-015 | sized-chunks 0.6.2→0.6.3 | **准入** | 上游 InlineArray 的 3 条回归测试；6 项 SB/TB 配置 |
| L-016 | sized-chunks 0.6.2→0.6.3 | **准入** | 上游回归测试 `iterator_too_long`；3 项 TB 配置 |
| L-001 | base64 0.5.1→0.5.2 | 受阻 | 32 位平台的整数溢出；回归测试是对私有函数的断言 |
| L-005 | simd-json 0.1.14→0.1.15 | 受阻 | 只支持 x86_64 |
| L-006 | smallvec 0.6.9→0.6.10 | 待决策 | 两端固有 UB 先于目标（D3） |
| L-007 | libflate 0.1.24→0.1.25 | 待决策 | 没有测试（D1） |
| L-008 | smallvec 0.6.9→0.6.10 | 待决策 | 两端固有 UB 先于目标（D3） |
| L-009 | chttp 0.1.2→0.1.3 | 受阻 | 目标在私有类型上，公开接口不可达 |
| L-010 | generator 0.6.17→0.6.18 | 受阻 | 只支持 x86_64（D4） |
| L-011 | linea 0.9.4→0.9.5 | 受阻 | 源码在 rustc 1.94 下无法编译（D4） |
| L-038 | postscript 0.13.2→0.14.0 | 待决策 | 原版自带单元测试能报 UB，但没有两端相同的测试（D1） |
| L-043 | uu_od 0.0.3→0.0.4 | 待决策 | 没有测试；依赖钉到 uucore 0.0.8 后可构建（D1） |
| L-046 | stackvector 1.0.8→1.0.9 | 待决策 | 两端固有 UB 先于目标（D3） |
| L-048 | outer_cgi 0.2.0→0.2.1 | 受阻 | macOS 下无法编译（D4） |
| L-050 | derive-com-impl 0.1.1→0.2.0 | 受阻 | Windows COM 接口（D4） |
| L-051 | flumedb 0.1.5→0.1.6 | 待决策 | 没有测试（D1） |
| L-055 | tremor-script 0.11.5→0.11.6 | 受阻 | 依赖在 aarch64 上无法编译（D4） |
| L-056 | tremor-script 0.11.5→0.11.6 | 受阻 | 同上；与 L-055 是同一修复的两个公告 |
| L-057 | tectonic_xdv 0.1.11→0.1.12 | 待决策 | 没有测试（D1） |
| L-060 | capnp 0.15.1→0.15.2 | 待决策 | 没有测试（D1） |
| L-062 | vm-memory 0.12.1→0.12.2 | 待决策 | 没有测试（D1） |

队列现状：admitted 4、blocked 12、needs_decision 12、review 18。

## 三题的证据

参考修复都是上游的修复发行版本身（`repair.kind = reference_release`，`revision` 写准确发行版）。两端锁定的注册表包集合相同，锁文件只差 crate 自己的版本行，`stage.py verify` 逐字比对。每题的事实：

- **L-012 string-interner**（CVE-2019-16882）。原版 0.7.0 派生 `Clone`，克隆体的哈希表键（`InternalStrRef`）仍指向原驻留器的 `Box<str>`；原驻留器释放后查询，`InternalStrRef::as_str` 在 `src/lib.rs:165:12` 解引用已释放内存。Tree Borrows × 种子 0/1/2 一致；原生下测试断言失败。修复版 0.7.1（手写 `Clone` 重建哈希表）3 项 TB 配置通过。正常客户端（驻留与解析、克隆后两端可用、收集与收缩）在两端 TB 与原生均通过；上游套件原生 dev/release 与文档测试、Miri TB 两端均通过。Stacked Borrows 对这种裸指针键在修复版同样报错（`lib.rs:158:18`），所以只登记 TB。
- **L-015 sized-chunks**（CVE-2020-25794）。原版 0.6.2 的 `InlineArray` 把长度写在缓冲区开头，元素区从偏移 4 开始，元素对齐要求更高时访问未对齐：`big_align_elem` 在 `src/inline_array/mod.rs:131:9` 报错，SB/TB × 3 个种子共 6 项一致；零大小类型的容量常量在原生编译时除以零。修复版 0.6.3 的 6 项 SB/TB 配置与原生均通过。正常客户端 8 项通过；原版上含 8 字节对齐元素的同样操作本身就在 `mod.rs:138:18` 报未对齐，属同一根因。
- **L-016 sized-chunks**（CVE-2020-25795）。原版 0.6.2 的 `Chunk::insert_from` 只按迭代器声明的长度做容量检查，却把迭代器的元素全部写出，`iterator_too_long` 在 `src/sized_chunk/mod.rs:274:9` 越界写入；Tree Borrows × 3 个种子一致，原生下不报错。修复版 0.6.3 的 3 项 TB 配置通过。同一文件里的 `issue_11_testcase3b`（迭代器中途恐慌）在原版因析构中的断言而中止、修复版通过：原版结果是中止而不是 UB 诊断，只作佐证登记，不计入目标。

sized-chunks 的上游套件在 Stacked Borrows 下两端都停在 `Chunk::force_copy`（281/289 行），与 A-108 当年的归因相同；L-016 的目标路径也经过它，所以 L-016 只登记 TB，L-015 的目标在 `InlineArray` 里，SB/TB 都登记。

## 同包与同源关系

- **L-015、L-016 与 A-108**：同一对发行版（0.6.2→0.6.3）。上游公告 RUSTSEC-2020-0041 一条覆盖三个 CVE，0.6.3 的变更日志把它们列为三处独立的健全性修复：`InlineArray` 的大对齐（L-015）、`Chunk::insert_from` 的长度信任（L-016）、`Chunk` 克隆的恐慌安全（A-108）。三者类型不同、函数不同、各有独立的回归测试，可以单独修复和单独评测，按“根因 + 可独立评测的维护改动”判为三题，归入同一隔离组 `A-108` 并带 `shared_group` 标记（与冻结集里 A-009/A-114、A-015/A-095 的处理一致）。若维护者认为同一条公告只能计一题，正式集减 2。
- **L-006 与 L-008**：同一对发行版上的两个公告（`extend` 的可恢复迭代器、`grow` 的容量簿记），测试一一对应，待决策。
- **L-055 与 L-056**：同一修复的两个公告，都没有可用的测试，未计。
- L-046 与 A-023（stackvector 1.2.0）、L-060 与 A-029（capnp 0.23.1）、L-006/L-008 与 A-049（smallvec 1.6.0）：版本线不同，根因不同。

## 工程恢复

88 个构建上下文全部解析，每个注册表包的 sha256 与 Cargo 稀疏索引校验值逐个核对。四处默认解析走不通，用 `tools/pin.py` 钉版（钉版与原因记在各自的 `resolve.json`）：

| 题 | 钉版 | 原因 |
|---|---|---|
| L-043 uu_od | uucore 0.0.8、getopts 0.2.21 | 依赖下界 `uucore >= 0.0.6` 会解析到 0.13，缺少它用到的宏；0.0.9 起 `collect_str` 改了签名 |
| L-048 outer_cgi | libc 0.2.189 | nix 0.10 用到的 `daemon`、`NOTE_REAP` 等符号在 libc 0.2.190 被移除 |
| L-011 linea | glium 0.16.0、xml-rs 0.3.8（已撤回） | 开发依赖链卡在全部被撤回的 xml-rs 0.3.x |
| L-055、L-056 tremor-script | simd-json-derive 0.2.2（已撤回） | 根依赖与其传递依赖 tremor-value 都要求已被全部撤回的 0.2.x |

L-048、L-011、L-055、L-056 解析出来之后仍然无法构建，原因见决策项 D4。

## 受控复核入口

受控根 `Miragent-A120-private/legacy46/`（本机工作副本与原工作区各一份）：

- `upstream/<编号>.diff`：46 题里 28 题的原版→修复版差异（纯文本，供核对修复范围）。
- `projects/<编号>/client/tests/upstream_*.rs`：移植的上游回归测试；`clients.json` 记录来源归档、行号范围、摘录 sha256 与新增行。`l012_normal.rs` 等是维护者写的正常功能客户端。
- `admissions/L-012.json`、`L-015.json`、`L-016.json`：准入声明（登记配置、原版诊断位置、正常客户端、套件与佐证回执）。
- `evidence/P5.129/<编号>.json`：读回核验的结果；sha256 写入 `status.jsonl` 的 `evidence`。
- `receipts/P5.129/`：本阶段全部回执；[receipts.zh.csv](receipts.zh.csv) 只列摘要与分类。
- `tools/upstream_port.py`（移植）、`tools/pin.py`（钉版解析）、`tools/declare.py`（写声明前先核验）、`tools/stage.py`（`verify all` 按各自阶段读回全部声明）。

## 已做检查

```sh
python3 -I -B evaluation/realworld/plan46/check.py --stage evaluation/realworld/P5.129 --previous evaluation/realworld/P5.128
# Added 3 ['L-012', 'L-015', 'L-016'] removed 0 [] legacy 4 total 94
# Groups 86 goals 138 configurations 276 queue {'admitted': 4, 'blocked': 12, 'needs_decision': 12, 'review': 18}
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

### D1 · 没有测试的题（更新）

P5.128 提出的三个选项不变。本阶段把严格口径能做的做完了：上游回归测试这条路已用尽，之后再没有新 admit 的来源。仍待决定的题：本批 10 道 needs_decision 里除 L-006、L-008、L-046（见 D3）外的 7 道（L-007、L-038、L-043、L-051、L-057、L-060、L-062），加上 L-037；P5.130、P5.131 的 18 题没有发行对照，也没有上游测试，同样卡在这里。

- A 维持严格口径：这些题保持受阻/待决策，正式集停在 94（加上 P5.132 可能的个别补证）。
- B 授权把 V2 登记目标的操作序列绑定到真实 crate 的公开接口，逐题记录映射。
- C 补齐 B112、B113、B116 整包（L-032、L-049、L-061）。

建议不变。计数影响：A 约 94；B、C 都走时上限仍是 136，需扣除 D3、D4、D5 里不能作运行题的。

### D3 · 两端都有先于目标的固有 UB（扩大）

P5.128 的 L-019 之外，本阶段又确认 3 道：L-006、L-008（`SmallVec::new()` 在 `lib.rs:410:49`）、L-046（`StackVec` 构造在 `lib.rs:307:23`）。上游自己的回归测试也停在同一处，维护修订无法让原版先报目标 UB。建议同 L-019：另列为编译差分或特殊题，不计入运行题。计数影响：运行题 −4。

### D4 · 平台与工具链（新增）

| 题 | 限制 |
|---|---|
| L-005 simd-json 0.1.x、L-010 generator 0.6.x | 源码只支持 x86_64（SSE 内建类型、`detail::asm`） |
| L-055、L-056 tremor-script 0.11.x | 依赖 simd-json 0.4.15 在 aarch64 上启用已删除的 nightly 特性 `stdsimd` |
| L-011 linea 0.9.x | 源码在 rustc 1.94 下无法编译，开发依赖用到已删除的编译器插件 |
| L-048 outer_cgi 0.2.x | `src/unix.rs` 按 Linux 的 `mode_t` 写成，macOS 下类型不符 |
| L-050 derive-com-impl | 漏洞在 Windows COM 接口 |
| L-001 base64 0.5.1 | 溢出只在 32 位平台发生 |

选项：维持单一登记环境（这些题保持受阻）；或登记补充环境（x86_64 目标、Linux/Windows 目标或旧工具链），每道题另记环境指纹，与现有 94 题分开统计。建议先不扩大环境。计数影响：扩大后最多再增加 8 道，但每道仍需要可用的测试（D1）。

### D5 · 目标在公开接口上不可达（新增）

L-009 chttp：CVE-2019-16140 的双重释放在私有类型 `Buffer` 的 `From` 实现上，`mod buffer` 不公开，`Body` 也没有导出这个转换。外部测试无法到达，D1-B 也解决不了。建议记为受阻并关闭。

## 下一步

P5.130（8 题同源关系）与 P5.131（10 题自写防御性修复）的工程、依赖与上游套件已经跑完第一轮，接着做同源关系逐对判定和防御性修复；之后 P5.132 全量复核与交付。
