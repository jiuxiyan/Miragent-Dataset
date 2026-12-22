# M-213 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；缓冲区 buf 的构造与按掩码读取 4 个通道的调用都在 main 的 unsafe 块内）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::intrinsics::simd::simd_masked_load`（写 `std::intrinsics::simd::simd_masked_load(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_masked_load(..)`）、调用 `core::intrinsics::simd::simd_masked_load`（写 `core::intrinsics::simd::simd_masked_load(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `simd_masked_load(..)`）、调用 `load_select`（`load_select(..)`、`.load_select(..)`，带尖括号的限定写法亦可）、调用 `load_select_unchecked`（`load_select_unchecked(..)`、`.load_select_unchecked(..)`，带尖括号的限定写法亦可）、调用 `load_select_ptr`（`load_select_ptr(..)`、`.load_select_ptr(..)`，带尖括号的限定写法亦可）、调用 `gather_select`（`gather_select(..)`、`.gather_select(..)`，带尖括号的限定写法亦可）、调用 `gather_select_unchecked`（`gather_select_unchecked(..)`、`.gather_select_unchecked(..)`，带尖括号的限定写法亦可）、调用 `gather_select_ptr`（`gather_select_ptr(..)`、`.gather_select_ptr(..)`，带尖括号的限定写法亦可）、经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、调用 `read_unaligned`（`read_unaligned(..)`、`.read_unaligned(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`、下标表达式 `buf[i]`（对变量 `buf` 按下标取值，如 `let x = buf[3];`、`if buf[i] == 2`；取子切片 `buf[a..b]`、赋值 `buf[i] = v` 与字段访问不算）、调用 `Simd::from_array`（写 `Simd::from_array(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_array(..)`）、调用 `from_slice`（`from_slice(..)`、`.from_slice(..)`，带尖括号的限定写法亦可）、方法调用 `.copy_from_slice(..)`、调用 `copy`（`copy(..)`、`.copy(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::copy`（写 `std::ptr::copy(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy(..)`）、调用 `ptr::copy`（写 `ptr::copy(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy(..)`）、调用 `copy_nonoverlapping`（`copy_nonoverlapping(..)`、`.copy_nonoverlapping(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::copy_nonoverlapping`（写 `std::ptr::copy_nonoverlapping(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `copy_nonoverlapping(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
