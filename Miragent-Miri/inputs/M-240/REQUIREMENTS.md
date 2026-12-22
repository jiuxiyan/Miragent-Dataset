# M-240 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `Exhaustive`：enum Exhaustive { A(u8) = 42 }（#[repr(u8)]，size_of::<Exhaustive>() 为 2）（crate 根）
  - `NonExhaustive`：enum NonExhaustive { A(u8) = 42 }（#[repr(u8)]、#[non_exhaustive]，size_of::<NonExhaustive>() 为 2）（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：模式 `Exhaustive::A(..)`（在 `match`、`let` 等处仍写出该变体的模式，如 `Exhaustive::A(_) => ..`、`Exhaustive::A { .. }`；写成调用形式也算）
  - 必须：模式 `NonExhaustive::A(..)`（在 `match`、`let` 等处仍写出该变体的模式，如 `NonExhaustive::A(_) => ..`、`NonExhaustive::A { .. }`；写成调用形式也算）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
