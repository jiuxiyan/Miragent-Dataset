# M-428 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `MySlice`：struct MySlice { prefix: u64, tail: [u8] }（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::mem::transmute`（写 `std::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `core::mem::transmute`（写 `core::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `mem::transmute`（写 `mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `transmute`（`transmute(..)`、`.transmute(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::from_raw_parts`（写 `std::ptr::from_raw_parts(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_raw_parts(..)`）、调用 `ptr::from_raw_parts`（写 `ptr::from_raw_parts(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_raw_parts(..)`）、调用 `from_raw_parts`（`from_raw_parts(..)`、`.from_raw_parts(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::from_raw_parts_mut`（写 `std::ptr::from_raw_parts_mut(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_raw_parts_mut(..)`）、调用 `ptr::from_raw_parts_mut`（写 `ptr::from_raw_parts_mut(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_raw_parts_mut(..)`）、调用 `from_raw_parts_mut`（`from_raw_parts_mut(..)`、`.from_raw_parts_mut(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
修复后的程序不得留下未释放的堆分配：隐藏检查在进程结束时报泄漏，原题里有意不释放的写法（如 `Box::leak`、`mem::forget`）需要改成不泄漏的写法。
