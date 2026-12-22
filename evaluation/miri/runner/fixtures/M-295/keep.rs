// 新增独立检查（structural 范围）。核心操作全部写在 main 的函数体内，写入的结果留在
// main 的局部变量里，外部只能观察修复后的入口能否重复完成。
// 若入口仍经已被弹出借用栈的指针写入，Miri 报告 Undefined Behavior，该测试失败。
// 该观察不依赖运行结果：default-strict 与官方目标是同一解释器配置。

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
