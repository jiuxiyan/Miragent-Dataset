# M-119 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `S`：pub struct S(i32);（crate 根，main 之前的顶层类型定义，不带派生属性，字段不带 pub）
  - `change_arg`：fn change_arg(mut x: S)（crate 根，main 之后的顶层函数（不带 pub））
  - `main`：fn main()（crate 根，程序入口）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `change_arg`（`change_arg(..)`、`.change_arg(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
