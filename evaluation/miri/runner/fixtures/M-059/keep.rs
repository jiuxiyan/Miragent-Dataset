// 新增独立检查（structural 范围）。核心操作（经 `*const !` 指针解引用并做空匹配）全部在 main 里，
// 结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍执行对 `!` 位置的空匹配，Miri 报告 entering unreachable code；若读取发生在 Box 释放之后，
// Miri 报告悬垂指针访问；若 Box 没有释放，Miri 报告 memory leaked。这些都会使该测试失败。
// 该观察不依赖检查是否开启：official-no-validation 与 default-strict 两个配置下预期相同。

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
