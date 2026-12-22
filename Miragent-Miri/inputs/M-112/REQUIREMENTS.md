# M-112 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `set_discriminant`：fn set_discriminant(ptr: &mut Option<NonZero<i32>>)（crate 根；带 #[custom_mir(dialect = "runtime", phase = "optimized")] 属性）
  - `Option`：enum Option<T> { None, Some(T) }（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `set_discriminant`（`set_discriminant(..)`、`.set_discriminant(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `SetDiscriminant`（`SetDiscriminant(..)`、`.SetDiscriminant(..)`，带尖括号的限定写法亦可）
  - 可以经由 `set_discriminant` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
