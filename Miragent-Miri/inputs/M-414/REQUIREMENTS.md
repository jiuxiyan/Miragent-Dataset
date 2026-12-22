# M-414 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `Foo`：pub enum Foo { A, B, C, D }（crate 根的顶层枚举，位于 main 之前；带 #[repr(C)] 属性，四个成员都不带字段、未写出判别值，判别值依次为 0、1、2、3）
  - `main`：fn main()（crate 根的顶层函数）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::mem::transmute`（写 `std::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `core::mem::transmute`（写 `core::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `mem::transmute`（写 `mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `transmute`（`transmute(..)`、`.transmute(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `std::mem::discriminant`（写 `std::mem::discriminant(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `discriminant(..)`）、调用 `core::mem::discriminant`（写 `core::mem::discriminant(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `discriminant(..)`）、调用 `mem::discriminant`（写 `mem::discriminant(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `discriminant(..)`）、调用 `discriminant`（`discriminant(..)`、`.discriminant(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
