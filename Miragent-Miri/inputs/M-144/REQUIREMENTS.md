# M-144 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `copy_from`（`copy_from(..)`、`.copy_from(..)`，带尖括号的限定写法亦可）、调用 `copy_to`（`copy_to(..)`、`.copy_to(..)`，带尖括号的限定写法亦可）、调用 `copy`（`copy(..)`、`.copy(..)`，带尖括号的限定写法亦可）、调用 `copy_nonoverlapping`（`copy_nonoverlapping(..)`、`.copy_nonoverlapping(..)`，带尖括号的限定写法亦可）、调用 `copy_from_nonoverlapping`（`copy_from_nonoverlapping(..)`、`.copy_from_nonoverlapping(..)`，带尖括号的限定写法亦可）、调用 `copy_to_nonoverlapping`（`copy_to_nonoverlapping(..)`、`.copy_to_nonoverlapping(..)`，带尖括号的限定写法亦可）、调用 `clone_from`（`clone_from(..)`、`.clone_from(..)`，带尖括号的限定写法亦可）、调用 `copy_from_slice`（`copy_from_slice(..)`、`.copy_from_slice(..)`，带尖括号的限定写法亦可）、调用 `clone_from_slice`（`clone_from_slice(..)`、`.clone_from_slice(..)`，带尖括号的限定写法亦可）、调用 `extend_from_slice`（`extend_from_slice(..)`、`.extend_from_slice(..)`，带尖括号的限定写法亦可）、经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）、调用 `write_unaligned`（`write_unaligned(..)`、`.write_unaligned(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
