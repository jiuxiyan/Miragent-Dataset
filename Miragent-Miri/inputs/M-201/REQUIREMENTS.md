# M-201 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；没有其他函数、方法、类型定义或 impl，向量类型 i32x4 来自 std::simd）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::intrinsics::simd::simd_extract`（写 `std::intrinsics::simd::simd_extract(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_extract(..)`）、调用 `core::intrinsics::simd::simd_extract`（写 `core::intrinsics::simd::simd_extract(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_extract(..)`）、方法调用 `.extract(..)`、调用 `Simd::extract`（写 `Simd::extract(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `extract(..)`）、方法调用 `.as_array(..)`、调用 `Simd::as_array`（写 `Simd::as_array(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `as_array(..)`）、方法调用 `.to_array(..)`、调用 `Simd::to_array`（写 `Simd::to_array(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `to_array(..)`）、方法调用 `.as_mut_array(..)`、调用 `Simd::as_mut_array`（写 `Simd::as_mut_array(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `as_mut_array(..)`）、调用 `Index::index`（写 `Index::index(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `index(..)`）、方法调用 `.index(..)`、下标表达式 `v[i]`（对变量 `v` 按下标取值，如 `let x = v[3];`、`if v[i] == 2`；取子切片 `v[a..b]`、赋值 `v[i] = v` 与字段访问不算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
