# M-093 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `P`：static P: AtomicPtr<u8> = AtomicPtr::new(core::ptr::null_mut());（crate 根的静态变量）
  - `spawn_thread`：fn spawn_thread() -> JoinHandle<()>（crate 根的私有顶层函数；工作线程体是它内部的闭包）
  - `finish`：fn finish(t: JoinHandle<()>, val_ptr: *mut u8)（crate 根的私有顶层函数）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `spawn_thread`（`spawn_thread(..)`、`.spawn_thread(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `finish`（`finish(..)`、`.finish(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `spawn`（`spawn(..)`、`.spawn(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `store`（`store(..)`、`.store(..)`，带尖括号的限定写法亦可）、调用 `swap`（`swap(..)`、`.swap(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange`（`compare_exchange(..)`、`.compare_exchange(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange_weak`（`compare_exchange_weak(..)`、`.compare_exchange_weak(..)`，带尖括号的限定写法亦可）
  - 至少其一：调用 `load`（`load(..)`、`.load(..)`，带尖括号的限定写法亦可）、调用 `swap`（`swap(..)`、`.swap(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange`（`compare_exchange(..)`、`.compare_exchange(..)`，带尖括号的限定写法亦可）、调用 `compare_exchange_weak`（`compare_exchange_weak(..)`、`.compare_exchange_weak(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`
  - 可以经由 `spawn_thread`、`finish` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
