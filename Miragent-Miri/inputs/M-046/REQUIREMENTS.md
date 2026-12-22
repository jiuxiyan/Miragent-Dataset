# M-046 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `helper`：fn helper(val: Box<Cell<u8>>, ptr: *const Cell<u8>) -> u8（crate 根，位于 main 之前的顶层函数（不带 pub））
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `helper`（`helper(..)`、`.helper(..)`，带尖括号的限定写法亦可）
  - 至少其一：方法调用 `.set(..)`、调用 `Cell::set`（写 `Cell::set(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `set(..)`）、经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）、方法调用 `.replace(..)`
  - 可以经由 `helper` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
