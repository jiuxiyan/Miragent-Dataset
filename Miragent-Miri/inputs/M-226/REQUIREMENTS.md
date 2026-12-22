# M-226 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；右移在 main 的 unsafe 块内完成，程序没有其他函数、类型或 impl）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `unchecked_shr`（`unchecked_shr(..)`、`.unchecked_shr(..)`，带尖括号的限定写法亦可）、中缀运算符 `>>`（含复合赋值）、调用 `Shr::shr`（写 `Shr::shr(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `shr(..)`）、方法调用 `.shr(..)`、调用 `checked_shr`（`checked_shr(..)`、`.checked_shr(..)`，带尖括号的限定写法亦可）、调用 `wrapping_shr`（`wrapping_shr(..)`、`.wrapping_shr(..)`，带尖括号的限定写法亦可）、调用 `overflowing_shr`（`overflowing_shr(..)`、`.overflowing_shr(..)`，带尖括号的限定写法亦可）、调用 `i64::shr`（写 `i64::shr(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `shr(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
