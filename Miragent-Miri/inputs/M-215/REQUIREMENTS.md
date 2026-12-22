# M-215 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；main 之外没有函数、方法、impl 或类型定义）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::intrinsics::simd::simd_masked_store`（写 `std::intrinsics::simd::simd_masked_store(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_masked_store(..)`）、调用 `core::intrinsics::simd::simd_masked_store`（写 `core::intrinsics::simd::simd_masked_store(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_masked_store(..)`）、调用 `store_select`（`store_select(..)`、`.store_select(..)`，带尖括号的限定写法亦可）、调用 `store_select_unchecked`（`store_select_unchecked(..)`、`.store_select_unchecked(..)`，带尖括号的限定写法亦可）、调用 `store_select_ptr`（`store_select_ptr(..)`、`.store_select_ptr(..)`，带尖括号的限定写法亦可）、经下标写入 `buf[i] = v`（含 `v[i] += 1` 等复合赋值）、经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）、调用 `write_unaligned`（`write_unaligned(..)`、`.write_unaligned(..)`，带尖括号的限定写法亦可）、下标表达式 `buf[i]`（对变量 `buf` 按下标取值，如 `let x = buf[3];`、`if buf[i] == 2`；取子切片 `buf[a..b]`、赋值 `buf[i] = v` 与字段访问不算）、方法调用 `.copy_to_slice(..)`、方法调用 `.copy_from_slice(..)`、调用 `copy`（`copy(..)`、`.copy(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::copy`（写 `std::ptr::copy(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy(..)`）、调用 `ptr::copy`（写 `ptr::copy(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy(..)`）、调用 `copy_nonoverlapping`（`copy_nonoverlapping(..)`、`.copy_nonoverlapping(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::copy_nonoverlapping`（写 `std::ptr::copy_nonoverlapping(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy_nonoverlapping(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
