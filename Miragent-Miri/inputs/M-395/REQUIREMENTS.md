# M-395 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `MyAlloc`：struct MyAlloc(usize, usize)（crate 根；带 #[allow(unused)] 属性的元组结构体，两个字段都是 usize）
  - `MyAlloc::allocate`：fn allocate(&self, _layout: Layout) -> Result<NonNull<[u8]>, std::alloc::AllocError>（crate 根；unsafe impl std::alloc::Allocator for MyAlloc 的关联方法，原题里方法体是 unimplemented!()）
  - `MyAlloc::deallocate`：unsafe fn deallocate(&self, _ptr: NonNull<u8>, _layout: Layout)（crate 根；unsafe impl std::alloc::Allocator for MyAlloc 的关联方法，原题里方法体是 unimplemented!()）
  - `MyBox`：struct MyBox<T> { ptr: NonNull<T>, alloc: MyAlloc }（crate 根；带 #[repr(C)] 属性）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `std::mem::transmute`（写 `std::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `core::mem::transmute`（写 `core::mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `mem::transmute`（写 `mem::transmute(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `transmute(..)`）、调用 `transmute`（`transmute(..)`、`.transmute(..)`，带尖括号的限定写法亦可）、调用 `Box::from_raw_in`（写 `Box::from_raw_in(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `from_raw_in(..)`）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
