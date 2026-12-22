# M-368 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；程序只有这一个顶层函数）
  - `HasDrop`：#[repr(transparent)] struct HasDrop(u8)，并实现 Drop（drop(&mut self) 的函数体为空）（crate 根；私有类型）
  - `PartialDrop`：#[repr(C, align(2))] struct PartialDrop { a: HasDrop, b: u8 }（crate 根；私有类型，字段 a、b 为私有）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `core::ptr::drop_in_place`（写 `core::ptr::drop_in_place(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `drop_in_place(..)`）、调用 `std::ptr::drop_in_place`（写 `std::ptr::drop_in_place(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `drop_in_place(..)`）、调用 `ptr::drop_in_place`（写 `ptr::drop_in_place(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `drop_in_place(..)`）、调用 `drop_in_place`（`drop_in_place(..)`、`.drop_in_place(..)`，带尖括号的限定写法亦可）、调用 `drop`（`drop(..)`、`.drop(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
