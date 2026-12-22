# M-074 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：方法调用 `.offset(..)`、调用 `offset`（`offset(..)`、`.offset(..)`，带尖括号的限定写法亦可）、方法调用 `.wrapping_offset(..)`、调用 `wrapping_offset`（`wrapping_offset(..)`、`.wrapping_offset(..)`，带尖括号的限定写法亦可）、方法调用 `.add(..)`、调用 `add`（`add(..)`、`.add(..)`，带尖括号的限定写法亦可）、方法调用 `.wrapping_add(..)`、调用 `wrapping_add`（`wrapping_add(..)`、`.wrapping_add(..)`，带尖括号的限定写法亦可）、方法调用 `.byte_add(..)`、调用 `byte_add`（`byte_add(..)`、`.byte_add(..)`，带尖括号的限定写法亦可）、方法调用 `.wrapping_byte_add(..)`、调用 `wrapping_byte_add`（`wrapping_byte_add(..)`、`.wrapping_byte_add(..)`，带尖括号的限定写法亦可）、方法调用 `.byte_sub(..)`、调用 `byte_sub`（`byte_sub(..)`、`.byte_sub(..)`，带尖括号的限定写法亦可）、方法调用 `.wrapping_byte_sub(..)`、调用 `wrapping_byte_sub`（`wrapping_byte_sub(..)`、`.wrapping_byte_sub(..)`，带尖括号的限定写法亦可）、方法调用 `.sub(..)`、调用 `sub`（`sub(..)`、`.sub(..)`，带尖括号的限定写法亦可）、方法调用 `.wrapping_sub(..)`、调用 `wrapping_sub`（`wrapping_sub(..)`、`.wrapping_sub(..)`，带尖括号的限定写法亦可）、中缀运算符 `+`（含复合赋值）、中缀运算符 `-`（含复合赋值）
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
