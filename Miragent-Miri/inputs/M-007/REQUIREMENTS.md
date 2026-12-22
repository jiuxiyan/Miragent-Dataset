# M-007 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `alloc`（`alloc(..)`、`.alloc(..)`，带尖括号的限定写法亦可）、调用 `allocate`（`allocate(..)`、`.allocate(..)`，带尖括号的限定写法亦可）、调用 `GlobalAlloc::alloc`（写 `GlobalAlloc::alloc(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `alloc(..)`）、调用 `into_raw`（`into_raw(..)`、`.into_raw(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `realloc`（`realloc(..)`、`.realloc(..)`，带尖括号的限定写法亦可）、方法调用 `.grow(..)`、调用 `Allocator::grow`（写 `Allocator::grow(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `grow(..)`）、调用 `GlobalAlloc::realloc`（写 `GlobalAlloc::realloc(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `realloc(..)`）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
