# M-418 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根；程序没有其他函数、类型或 impl）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：方法调用 `.assume_init(..)`、调用 `MaybeUninit::assume_init`（写 `MaybeUninit::assume_init(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `assume_init(..)`）、经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`
  - 至少其一：中缀运算符 `+`（含复合赋值）、方法调用 `.add(..)`、调用 `Add::add`（写 `Add::add(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `add(..)`）、调用 `i32::add`（写 `i32::add(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `add(..)`）、调用 `checked_add`（`checked_add(..)`、`.checked_add(..)`，带尖括号的限定写法亦可）、调用 `wrapping_add`（`wrapping_add(..)`、`.wrapping_add(..)`，带尖括号的限定写法亦可）、调用 `saturating_add`（`saturating_add(..)`、`.saturating_add(..)`，带尖括号的限定写法亦可）、调用 `overflowing_add`（`overflowing_add(..)`、`.overflowing_add(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
