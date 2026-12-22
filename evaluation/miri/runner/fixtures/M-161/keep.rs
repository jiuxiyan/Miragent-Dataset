// 新增独立检查（structural 范围）。核心操作与结果都在 main 内部完成，结果不被外部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍以 NaN 之类无法由 u32 表示的操作数调用 float_to_int_unchecked，
// Miri 报告 Undefined Behavior 并中止；若入口 panic，catch_unwind 捕获后该次不计入。
// 两种情况该测试都会失败。该观察不依赖任何运行结果：default-strict 下预期相同。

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
