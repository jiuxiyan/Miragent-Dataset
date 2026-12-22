# M-297 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `SendPtr`：#[derive(Copy, Clone)] struct SendPtr(*mut u8); unsafe impl Send for SendPtr {}（crate 根）
  - `thread_1`：fn thread_1(p: SendPtr)（crate 根）
  - `thread_2`：fn thread_2(p: SendPtr)（crate 根）
  - `main`：fn main()（crate 根；线程体是 main 内部的闭包）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `thread_1`（`thread_1(..)`、`.thread_1(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `thread_2`（`thread_2(..)`、`.thread_2(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `spawn`（`spawn(..)`、`.spawn(..)`，带尖括号的限定写法亦可）、调用 `spawn_scoped`（`spawn_scoped(..)`、`.spawn_scoped(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）
  - 至少其一：由解引用建立共享引用 `&*p`（经裸指针 / 引用解引用出位置再取共享引用，如 `let r = &*p;`）、经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`
  - 可以经由 `thread_1`、`thread_2` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
