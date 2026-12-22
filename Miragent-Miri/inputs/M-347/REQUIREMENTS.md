# M-347 · 任务约束

- 只允许修改 `src/nested/nested/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根（去注释原题第 6 行）；程序没有其他自有函数、类型或 impl）
  - `utils::run_provenance_gc`：#[path = "../../../utils/mod.rs"] mod utils;（调用形式 utils::run_provenance_gc();）（crate 根下的 mod utils（去注释原题第 3–4 行）；函数定义在上游辅助模块 utils/mod.rs，候选不可修改）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `utils::run_provenance_gc`（写 `utils::run_provenance_gc(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `run_provenance_gc(..)`）、调用 `miri_run_provenance_gc`（`miri_run_provenance_gc(..)`、`.miri_run_provenance_gc(..)`，带尖括号的限定写法亦可）
  - 至少其一：解引用 `*p`、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、调用 `read_unaligned`（`read_unaligned(..)`、`.read_unaligned(..)`，带尖括号的限定写法亦可）、调用 `as_ref`（`as_ref(..)`、`.as_ref(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
