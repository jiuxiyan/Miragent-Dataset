# M-016 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `demo_box_advanced_unique`：fn demo_box_advanced_unique(mut our: Box<i32>) -> i32（crate 根，位于 main 之前的顶层函数（不带 pub））
  - `LEAK`：static mut LEAK: *mut i32（crate 根，位于 use std::ptr; 之后的顶层静态变量）
  - `unknown_code_2`：fn unknown_code_2()（crate 根，位于 unknown_code_1 之后的顶层函数（不带 pub））
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 必须：调用 `demo_box_advanced_unique`（`demo_box_advanced_unique(..)`、`.demo_box_advanced_unique(..)`，带尖括号的限定写法亦可）
  - 必须：调用 `unknown_code_2`（`unknown_code_2(..)`、`.unknown_code_2(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针写入 `*p = v`（含 `*p += v` 等复合赋值）、方法调用 `.write(..)`、调用 `std::ptr::write`（写 `std::ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `ptr::write`（写 `ptr::write(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `write(..)`）、调用 `write`（`write(..)`、`.write(..)`，带尖括号的限定写法亦可）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`
  - 可以经由 `demo_box_advanced_unique` 间接完成

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
