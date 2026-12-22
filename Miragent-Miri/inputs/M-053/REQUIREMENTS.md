# M-053 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；main 内声明局部静态量 X（i32，初值 0），把它转成 *const AtomicI32 后完成一次原子 compare_exchange）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：调用 `AtomicI32::compare_exchange`（写 `AtomicI32::compare_exchange(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `compare_exchange(..)`）、方法调用 `.compare_exchange(..)`、调用 `AtomicI32::compare_exchange_weak`（写 `AtomicI32::compare_exchange_weak(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `compare_exchange_weak(..)`）、方法调用 `.compare_exchange_weak(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
评测会在同一进程内多次调用 `main`：原题的 `static` 变量在调用之间保留其值，修复后的程序在连续调用下同样不得出现未定义行为。
