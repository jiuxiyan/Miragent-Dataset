# M-047 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `TwoPtrs`：type TwoPtrs = i128（target_pointer_width = "64"）/ type TwoPtrs = i64（target_pointer_width = "32"）：两个字宽的整数类型别名，size_of::<TwoPtrs>() == 2 * size_of::<usize>()（crate 根）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：中缀运算符 `&`（含复合赋值）、调用 `BitAnd::bitand`（写 `BitAnd::bitand(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `bitand(..)`）、方法调用 `.bitand(..)`、中缀运算符 `|`（含复合赋值）、调用 `BitOr::bitor`（写 `BitOr::bitor(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `bitor(..)`）、方法调用 `.bitor(..)`、中缀运算符 `^`（含复合赋值）、调用 `BitXor::bitxor`（写 `BitXor::bitxor(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `bitxor(..)`）、方法调用 `.bitxor(..)`、调用 `Not::not`（写 `Not::not(..)`，带尖括号的限定写法亦可；已 `use` 引入该路径时也可只写 `not(..)`）、方法调用 `.not(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
