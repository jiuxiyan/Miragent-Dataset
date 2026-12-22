# M-077 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `LEAK`：static mut LEAK: usize = 0（crate 根）
  - `fill`：fn fill(v: &mut i32)（crate 根）
  - `evil`：fn evil()（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `fill`（`fill(..)`、`.fill(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `evil`（`evil(..)`、`.evil(..)`，带尖括号的限定写法亦可）
  - 至少其一：解引用 `*p`、方法调用 `.as_mut(..)`、方法调用 `.as_ref(..)`、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）
  - 至少其一：类型转换 `x as T`，T 以 `usize` 开头（如 `f as usize`；`use a::b as c` 的改名不算）、方法调用 `.expose_provenance(..)`
  - 可以经由 `fill`、`evil` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
