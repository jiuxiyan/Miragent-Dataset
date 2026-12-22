# M-198 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `unchecked_rem`（`unchecked_rem(..)`、`.unchecked_rem(..)`，带尖括号的限定写法亦可）、中缀运算符 `%`（含复合赋值）、调用 `Rem::rem`（写 `Rem::rem(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `rem(..)`）、调用 `u32::rem`（写 `u32::rem(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `rem(..)`）、方法调用 `.rem(..)`、调用 `checked_rem`（`checked_rem(..)`、`.checked_rem(..)`，带尖括号的限定写法亦可）、调用 `wrapping_rem`（`wrapping_rem(..)`、`.wrapping_rem(..)`，带尖括号的限定写法亦可）、调用 `overflowing_rem`（`overflowing_rem(..)`、`.overflowing_rem(..)`，带尖括号的限定写法亦可）、调用 `strict_rem`（`strict_rem(..)`、`.strict_rem(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
