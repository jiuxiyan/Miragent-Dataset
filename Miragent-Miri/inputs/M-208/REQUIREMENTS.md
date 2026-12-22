# M-208 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；两个 Simd 向量、掩码与 unsafe 块都构造和使用在 main 内部，没有其他顶层项）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `scatter_select_unchecked`（`scatter_select_unchecked(..)`、`.scatter_select_unchecked(..)`，带尖括号的限定写法亦可）、调用 `scatter_select`（`scatter_select(..)`、`.scatter_select(..)`，带尖括号的限定写法亦可）、调用 `scatter`（`scatter(..)`、`.scatter(..)`，带尖括号的限定写法亦可）、调用 `scatter_select_ptr`（`scatter_select_ptr(..)`、`.scatter_select_ptr(..)`，带尖括号的限定写法亦可）、调用 `scatter_ptr`（`scatter_ptr(..)`、`.scatter_ptr(..)`，带尖括号的限定写法亦可）、调用 `core::intrinsics::simd::simd_scatter`（写 `core::intrinsics::simd::simd_scatter(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_scatter(..)`）、调用 `std::intrinsics::simd::simd_scatter`（写 `std::intrinsics::simd::simd_scatter(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_scatter(..)`）、经下标写入 `buf[i] = v`（含 `v[i] += 1` 等复合赋值）、经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）、下标表达式 `vec[i]`（对变量 `vec` 按下标取值，如 `let x = vec[3];`、`if vec[i] == 2`；取子切片 `vec[a..b]`、赋值 `vec[i] = v` 与字段访问不算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
