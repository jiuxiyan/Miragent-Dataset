# M-064 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `via_ref`：fn via_ref(x: *const (i32, i32)) -> *const i32（crate 根）
  - `direct_raw`：fn direct_raw(x: *const (i32, i32)) -> *const i32（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `via_ref`（`via_ref(..)`、`.via_ref(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `direct_raw`（`direct_raw(..)`、`.direct_raw(..)`，带尖括号的限定写法亦可）
  - 至少其一：解引用 `*p`、类型转换 `x as *const T` 或 `x as *mut T`（裸指针类型；`use a::b as c` 的改名不算）、方法调用 `.cast(..)`
  - 可以经由 `via_ref` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
