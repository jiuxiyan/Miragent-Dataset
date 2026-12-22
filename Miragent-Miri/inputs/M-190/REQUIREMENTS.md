# M-190 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；程序没有其他函数、类型或 impl）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `byte_offset_from`（`byte_offset_from(..)`、`.byte_offset_from(..)`，带尖括号的限定写法亦可）、调用 `byte_offset_from_unsigned`（`byte_offset_from_unsigned(..)`、`.byte_offset_from_unsigned(..)`，带尖括号的限定写法亦可）、调用 `offset_from`（`offset_from(..)`、`.offset_from(..)`，带尖括号的限定写法亦可）、调用 `offset_from_unsigned`（`offset_from_unsigned(..)`、`.offset_from_unsigned(..)`，带尖括号的限定写法亦可）、调用 `ptr_offset_from`（`ptr_offset_from(..)`、`.ptr_offset_from(..)`，带尖括号的限定写法亦可）、调用 `ptr_offset_from_unsigned`（`ptr_offset_from_unsigned(..)`、`.ptr_offset_from_unsigned(..)`，带尖括号的限定写法亦可）、调用 `addr`（`addr(..)`、`.addr(..)`，带尖括号的限定写法亦可）、类型转换 `x as T`，T 以 `usize` 开头（如 `f as usize`；`use a::b as c` 的改名不算）、类型转换 `x as T`，T 以 `isize` 开头（如 `f as isize`；`use a::b as c` 的改名不算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
