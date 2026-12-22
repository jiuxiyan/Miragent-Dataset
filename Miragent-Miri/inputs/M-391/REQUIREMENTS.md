# M-391 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `byte_with_provenance`：fn byte_with_provenance<T>(val: u8, prov: *const T, frag_idx: usize) -> MaybeUninit<u8>（crate 根；位于 main 之前的顶层泛型函数）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `alloc_zeroed`（`alloc_zeroed(..)`、`.alloc_zeroed(..)`，带尖括号的限定写法亦可）、调用 `alloc`（`alloc(..)`、`.alloc(..)`，带尖括号的限定写法亦可）、调用 `allocate`（`allocate(..)`、`.allocate(..)`，带尖括号的限定写法亦可）、调用 `GlobalAlloc::alloc`（写 `GlobalAlloc::alloc(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `alloc(..)`）、调用 `into_raw`（`into_raw(..)`、`.into_raw(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）、调用 `write_unaligned`（`write_unaligned(..)`、`.write_unaligned(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、调用 `read_unaligned`（`read_unaligned(..)`、`.read_unaligned(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`、方法调用 `.cmp(..)`、调用 `Ord::cmp`（写 `Ord::cmp(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `cmp(..)`）
  - 至少其一：调用 `dealloc`（`dealloc(..)`、`.dealloc(..)`，带尖括号的限定写法亦可）、调用 `deallocate`（`deallocate(..)`、`.deallocate(..)`，带尖括号的限定写法亦可）、调用 `GlobalAlloc::dealloc`（写 `GlobalAlloc::dealloc(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `dealloc(..)`）、调用 `from_raw`（`from_raw(..)`、`.from_raw(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
