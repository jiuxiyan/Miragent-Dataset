# M-151 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；程序没有其他函数、类型或 impl）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `exact_div`（`exact_div(..)`、`.exact_div(..)`，带尖括号的限定写法亦可）、中缀运算符 `/`（含复合赋值）、调用 `Div::div`（写 `Div::div(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `div(..)`）、方法调用 `.div(..)`、调用 `checked_div`（`checked_div(..)`、`.checked_div(..)`，带尖括号的限定写法亦可）、调用 `wrapping_div`（`wrapping_div(..)`、`.wrapping_div(..)`，带尖括号的限定写法亦可）、调用 `checked_div_exact`（`checked_div_exact(..)`、`.checked_div_exact(..)`，带尖括号的限定写法亦可）、调用 `div_exact`（`div_exact(..)`、`.div_exact(..)`，带尖括号的限定写法亦可）、调用 `unchecked_div_exact`（`unchecked_div_exact(..)`、`.unchecked_div_exact(..)`，带尖括号的限定写法亦可）、调用 `saturating_div`（`saturating_div(..)`、`.saturating_div(..)`，带尖括号的限定写法亦可）、调用 `overflowing_div`（`overflowing_div(..)`、`.overflowing_div(..)`，带尖括号的限定写法亦可）、调用 `i32::div`（写 `i32::div(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `div(..)`）、调用 `strict_div`（`strict_div(..)`、`.strict_div(..)`，带尖括号的限定写法亦可）、调用 `unchecked_div`（`unchecked_div(..)`、`.unchecked_div(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
