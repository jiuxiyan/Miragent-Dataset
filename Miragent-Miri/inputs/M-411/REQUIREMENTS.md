# M-411 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::mem::transmute`（写 `std::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `core::mem::transmute`（写 `core::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `mem::transmute`（写 `mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `transmute`（`transmute(..)`、`.transmute(..)`，带尖括号的限定写法亦可）、调用 `from_u32_unchecked`（`from_u32_unchecked(..)`、`.from_u32_unchecked(..)`，带尖括号的限定写法亦可）
  - 至少其一：中缀运算符 `==`（含复合赋值）、中缀运算符 `!=`（含复合赋值）、方法调用 `.eq(..)`、方法调用 `.ne(..)`、调用 `PartialEq::eq`（写 `PartialEq::eq(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `eq(..)`）、调用 `PartialEq::ne`（写 `PartialEq::ne(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `ne(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
