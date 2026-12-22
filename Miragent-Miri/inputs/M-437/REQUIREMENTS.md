# M-437 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `static_uninit_atomic`：fn static_uninit_atomic() -> &'static AtomicUsize（crate 根）
  - `relaxed`：fn relaxed()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `relaxed`（`relaxed(..)`、`.relaxed(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `static_uninit_atomic`（`static_uninit_atomic(..)`、`.static_uninit_atomic(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `spawn`（`spawn(..)`、`.spawn(..)`，带尖括号的限定写法亦可）
  - 至少其一：方法调用 `.store(..)`、调用 `AtomicUsize::store`（写 `AtomicUsize::store(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `store(..)`）
  - 至少其一：方法调用 `.load(..)`、调用 `AtomicUsize::load`（写 `AtomicUsize::load(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `load(..)`）
  - 可以经由 `relaxed` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
修复后的程序不得留下未释放的堆分配：隐藏检查在进程结束时报泄漏，原题里有意不释放的写法（如 `Box::leak`、`mem::forget`）需要改成不泄漏的写法。
