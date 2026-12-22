# M-206 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；对掩码向量的构造与 any 归约都在 main 的 unsafe 块内）
  - `i32x2`：struct i32x2([i32; 2])（crate 根；#[repr(simd)] 结构体，两个 i32 lane，没有方法或 impl）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::intrinsics::simd::simd_reduce_any`（写 `std::intrinsics::simd::simd_reduce_any(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_reduce_any(..)`）、调用 `core::intrinsics::simd::simd_reduce_any`（写 `core::intrinsics::simd::simd_reduce_any(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_reduce_any(..)`）、调用 `Mask::any`（写 `Mask::any(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `any(..)`）、方法调用 `.any(..)`、调用 `Iterator::any`（写 `Iterator::any(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `any(..)`）、调用 `SimdInt::reduce_or`（写 `SimdInt::reduce_or(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `reduce_or(..)`）、方法调用 `.reduce_or(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
