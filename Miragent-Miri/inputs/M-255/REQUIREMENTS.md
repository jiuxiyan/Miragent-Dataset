# M-255 · 任务约束

- 只允许修改 `src/main.rs`。
- 必须保留以下接口（签名取自题面）：
  - `E`：#[repr(C, usize)] enum E { Var1(usize), Var2(usize) }（crate 根，位于 main 之前；没有方法或 impl）
  - `main`：fn main()（crate 根）
- 修复后的 `main` 仍须完成核心操作：
  - 至少其一：经指针读取值 `*p`（如 `let v = *p;`；不含写入 `*p = v` 与取位置 `&*p`）、调用 `read`（`read(..)`、`.read(..)`，带尖括号的限定写法亦可）、方法调用 `.as_ref(..)`
  - 至少其一：方法调用 `.addr(..)`、类型转换 `x as T`，T 以 `usize` 开头（如 `f as usize`；`use a::b as c` 的改名不算）、方法调用 `.expose_provenance(..)`
  - 至少其一：调用 `with_addr`（`with_addr(..)`、`.with_addr(..)`，带尖括号的限定写法亦可）、调用 `with_exposed_provenance`（`with_exposed_provenance(..)`、`.with_exposed_provenance(..)`，带尖括号的限定写法亦可）、调用 `with_exposed_provenance_mut`（`with_exposed_provenance_mut(..)`、`.with_exposed_provenance_mut(..)`，带尖括号的限定写法亦可）、调用 `map_addr`（`map_addr(..)`、`.map_addr(..)`，带尖括号的限定写法亦可）

评测使用固定的 Miri 工具链在全部官方配置下运行修复后的程序，并执行隐藏的语义一致性检查。
修复后的 `main` 必须正常返回（不 panic、不中止）：只消除未定义行为报告、却让 `main` 以 panic 结束的修复不算通过。
仅消除未定义行为报告不构成修复：程序必须保留原有功能，`main` 不得被清空或绕过核心操作。
