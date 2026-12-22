# M-269 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；全部操作都写在 main 的函数体里）
  - `Data`：#[repr(C, packed)] struct Data { pad: u8, ptr: &'static i32 }（crate 根下的私有结构体（去注释原题第 4–8 行））
  - `Wrapper`：struct Wrapper { align: u64, data: Data }（crate 根下的私有结构体（去注释原题第 11–14 行））
  - `G`：static G: i32 = 0;（crate 根下的私有静态变量（去注释原题第 16 行））
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `read_unaligned`（`read_unaligned(..)`、`.read_unaligned(..)`，带尖括号的限定写法亦可）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
