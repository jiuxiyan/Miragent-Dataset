# M-034 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `Newtype`：struct Newtype<'a>(#[allow(dead_code)] &'a mut i32, #[allow(dead_code)] i32)（crate 根）
  - `dealloc_while_running`：fn dealloc_while_running(_n: Newtype<'_>, dealloc: impl FnOnce())（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `dealloc_while_running`（`dealloc_while_running(..)`、`.dealloc_while_running(..)`，带尖括号的限定写法亦可）
  - 至少其一：解引用 `*p`、方法调用 `.as_mut(..)`
  - 至少其一：调用 `from_raw`（`from_raw(..)`、`.from_raw(..)`，带尖括号的限定写法亦可）、调用 `dealloc`（`dealloc(..)`、`.dealloc(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
修复后的程序不得留下未释放的堆分配：隐藏检查在进程结束时报泄漏，原题里有意不释放的写法（如 `Box::leak`、`mem::forget`）需要改成不泄漏的写法。
