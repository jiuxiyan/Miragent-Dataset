# M-096 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `convert`：fn convert(a: &AtomicU16) -> &[AtomicU8; 2]（crate 根的私有顶层函数；main 中的 a8 即其返回值）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `convert`（`convert(..)`、`.convert(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `spawn`（`spawn(..)`、`.spawn(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `store`（`store(..)`、`.store(..)`，带尖括号的限定写法亦可）、调用 `swap`（`swap(..)`、`.swap(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange`（`compare_exchange(..)`、`.compare_exchange(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange_weak`（`compare_exchange_weak(..)`、`.compare_exchange_weak(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `load`（`load(..)`、`.load(..)`，带尖括号的限定写法亦可）、调用 `swap`（`swap(..)`、`.swap(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange`（`compare_exchange(..)`、`.compare_exchange(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange_weak`（`compare_exchange_weak(..)`、`.compare_exchange_weak(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
