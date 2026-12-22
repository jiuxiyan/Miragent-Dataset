# M-111 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `Foo`：trait Foo: PartialEq<i32> + std::fmt::Debug + Send + Sync（crate 根）
  - `Foo::a`：fn a(&self) -> i32 { 10 }（trait Foo 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `Foo::z`：fn z(&self) -> i32 { 11 }（trait Foo 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `Foo::y`：fn y(&self) -> i32 { 12 }（trait Foo 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `Bar`：trait Bar: Foo（crate 根）
  - `Bar::b`：fn b(&self) -> i32 { 20 }（trait Bar 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `Bar::w`：fn w(&self) -> i32 { 21 }（trait Bar 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `Baz`：trait Baz: Bar（crate 根）
  - `Baz::c`：fn c(&self) -> i32 { 30 }（trait Baz 的默认方法（crate 根）；声明上带 #[allow(dead_code)]）
  - `<i32 as Foo>::a`：fn a(&self) -> i32 { 100 }（impl Foo for i32（crate 根））
  - `<i32 as Bar>::b`：fn b(&self) -> i32 { 200 }（impl Bar for i32（crate 根））
  - `<i32 as Baz>::c`：fn c(&self) -> i32 { 300 }（impl Baz for i32（crate 根））
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `a`（`a(..)`、`.a(..)`，带尖括号的限定写法亦可）、调用 `z`（`z(..)`、`.z(..)`，带尖括号的限定写法亦可）、调用 `y`（`y(..)`、`.y(..)`，带尖括号的限定写法亦可）、调用 `eq`（`eq(..)`、`.eq(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
