# M-205 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；原题另在 crate 根有一行 use std::simd::* 导入，没有其他函数、方法、impl 或类型定义）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `Simd::gather_select_unchecked`（写 `Simd::gather_select_unchecked(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_select_unchecked(..)`）、调用 `gather_select_unchecked`（`gather_select_unchecked(..)`、`.gather_select_unchecked(..)`，带尖括号的限定写法亦可）、调用 `Simd::gather_select`（写 `Simd::gather_select(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_select(..)`）、调用 `gather_select`（`gather_select(..)`、`.gather_select(..)`，带尖括号的限定写法亦可）、调用 `Simd::gather_or`（写 `Simd::gather_or(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_or(..)`）、调用 `gather_or`（`gather_or(..)`、`.gather_or(..)`，带尖括号的限定写法亦可）、调用 `Simd::gather_or_default`（写 `Simd::gather_or_default(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_or_default(..)`）、调用 `gather_or_default`（`gather_or_default(..)`、`.gather_or_default(..)`，带尖括号的限定写法亦可）、调用 `Simd::gather_select_ptr`（写 `Simd::gather_select_ptr(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_select_ptr(..)`）、调用 `gather_select_ptr`（`gather_select_ptr(..)`、`.gather_select_ptr(..)`，带尖括号的限定写法亦可）、调用 `Simd::gather_ptr`（写 `Simd::gather_ptr(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `gather_ptr(..)`）、调用 `gather_ptr`（`gather_ptr(..)`、`.gather_ptr(..)`，带尖括号的限定写法亦可）、下标表达式 `vec[i]`（对变量 `vec` 按下标取值，如 `let x = vec[3];`、`if vec[i] == 2`；取子切片 `vec[a..b]`、赋值 `vec[i] = v` 与字段访问不算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
