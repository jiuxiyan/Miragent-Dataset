# M-057 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `firstn`：fn firstn() -> impl Coroutine<Yield = u64, Return = ()>（crate 根）
  - `CoroutineIteratorAdapter`：struct CoroutineIteratorAdapter<G>(G);（crate 根）
  - `Iterator::next`：impl<G> Iterator for CoroutineIteratorAdapter<G> where G: Coroutine<Return = ()> { type Item = G::Yield; fn next(&mut self) -> Option<Self::Item> }（crate 根下 CoroutineIteratorAdapter<G> 的 Iterator 实现）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `next`（`next(..)`、`.next(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
