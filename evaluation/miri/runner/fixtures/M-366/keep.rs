// 新增独立检查（structural 范围）。核心操作（经裸指针完成两次 u32 写入）全部在 main 里完成，
// x 是 main 的局部数组、写入结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍在未对齐的指针上写入，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
// 该观察只依赖每个程序都有的 main，不引用任何其他名字。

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
