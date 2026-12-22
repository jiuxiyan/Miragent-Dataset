# M-132 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `S1`：#[repr(C)] struct S1(NonZero<i32>);（crate 根，位于 main 之前；字段不带 pub，按位置 0 访问）
  - `S2`：#[repr(C)] struct S2(i32);（crate 根，紧接 struct S1 之后；字段不带 pub，按位置 0 访问）
  - `callee`：fn callee(_s: S2)（crate 根，位于 main 之前，函数体为空）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `fnptr`（`fnptr(..)`、`.fnptr(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
