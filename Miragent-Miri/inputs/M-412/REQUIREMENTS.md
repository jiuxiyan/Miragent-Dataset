# M-412 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `MyUninit`：union MyUninit { init: (), uninit: [char; 1] }（crate 根；位于 main 之前的顶层 union）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：模式 `MyUninit(..)`（在 `match`、`let` 等处仍写出该变体的模式，如 `MyUninit(_) => ..`、`MyUninit { .. }`；写成调用形式也算）、调用 `std::mem::zeroed`（写 `std::mem::zeroed(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `zeroed(..)`）、调用 `mem::zeroed`（写 `mem::zeroed(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `zeroed(..)`）、调用 `zeroed`（`zeroed(..)`、`.zeroed(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
