// 新增独立检查（structural 范围）。核心操作全部在 main 的函数体内完成：经共享引用 shr_rw 向 RefCell
// 写入 1，再读回；读到的值在 main 内被使用后丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍在写入之后经已被弹出借用栈的 y 读取，Miri 报告 Stacked Borrows 的
// Undefined Behavior，该次调用不会正常完成，本测试失败。
// 该观察不依赖配置：default-strict 与官方目标是同一解释器配置，预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
