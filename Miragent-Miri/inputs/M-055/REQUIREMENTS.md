# M-055 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；main 内声明局部静态量 X（初值 AlignedI64(0)）并完成原子 load）
  - `AlignedI64`：#[repr(align(8))] struct AlignedI64(#[allow(dead_code)] i64)（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `AtomicI64::load`（写 `AtomicI64::load(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `load(..)`）、方法调用 `.load(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
