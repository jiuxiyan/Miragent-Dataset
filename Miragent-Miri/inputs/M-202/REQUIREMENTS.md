# M-202 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；向量构造与 to_int_unchecked 调用都在 main 的 unsafe 块内）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：方法调用 `.to_int_unchecked(..)`、调用 `SimdFloat::to_int_unchecked`（写 `SimdFloat::to_int_unchecked(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `to_int_unchecked(..)`）、方法调用 `.cast(..)`、调用 `SimdFloat::cast`（写 `SimdFloat::cast(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `cast(..)`）、调用 `core::intrinsics::simd::simd_cast`（写 `core::intrinsics::simd::simd_cast(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_cast(..)`）、调用 `std::intrinsics::simd::simd_cast`（写 `std::intrinsics::simd::simd_cast(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_cast(..)`）、调用 `core::intrinsics::simd::simd_as`（写 `core::intrinsics::simd::simd_as(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_as(..)`）、调用 `std::intrinsics::simd::simd_as`（写 `std::intrinsics::simd::simd_as(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_as(..)`）、类型转换 `x as T`，T 以 `i32` 开头（如 `f as i32`；`use a::b as c` 的改名不算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
