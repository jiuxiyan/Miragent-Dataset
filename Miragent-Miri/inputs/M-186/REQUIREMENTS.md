# M-186 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `deref_meta`：pub unsafe fn deref_meta(p: *const *const i32) -> ()（crate 根；函数体是 custom MIR（mir! 宏））
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `deref_meta`（`deref_meta(..)`、`.deref_meta(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `PtrMetadata`（`PtrMetadata(..)`、`.PtrMetadata(..)`，带尖括号的限定写法亦可）、调用 `ptr_metadata`（`ptr_metadata(..)`、`.ptr_metadata(..)`，带尖括号的限定写法亦可）、调用 `std::ptr::metadata`（写 `std::ptr::metadata(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `metadata(..)`）、调用 `metadata`（`metadata(..)`、`.metadata(..)`，带尖括号的限定写法亦可）、方法调用 `.to_raw_parts(..)`
  - 可以经由 `deref_meta` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
