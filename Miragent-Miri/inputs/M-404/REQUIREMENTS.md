# M-404 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `Trait`：trait Trait<U> { fn foo(&self) where U: HigherRanked { } }（crate 根；紧随其后的是它的 blanket 实现 impl<T, U> Trait<U> for T {}）
  - `Trait::foo`：fn foo(&self) where U: HigherRanked（trait Trait<U> 的默认方法（函数体为空））
  - `HigherRanked`：trait HigherRanked {}（crate 根；紧随其后的是 impl HigherRanked for for<'a> fn(&'a ()) {}）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::mem::transmute`（写 `std::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `core::mem::transmute`（写 `core::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `mem::transmute`（写 `mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `transmute`（`transmute(..)`、`.transmute(..)`，带尖括号的限定写法亦可）、类型转换 `x as *const T` 或 `x as *mut T`（裸指针类型；`use a::b as c` 的改名不算）
  - 至少其一：方法调用 `.foo(..)`、调用 `Trait::foo`（写 `Trait::foo(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `foo(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
