# M-109 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `T1::method1`：fn method1(self: Box<Self>);（trait T1（crate 根）；原题在该声明上带 #[allow(dead_code)]）
  - `T2::method2`：fn method2(self: Box<Self>);（trait T2（crate 根））
  - `<i32 as T1>::method1`：fn method1(self: Box<Self>) {}（impl T1 for i32（crate 根）；函数体为空）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `method2`（`method2(..)`、`.method2(..)`，带尖括号的限定写法亦可）、调用 `method1`（`method1(..)`、`.method1(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
