// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 线程 2 读到的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若两个线程对共享 AtomicUsize 的访问仍构成数据竞争（或开启 Stacked Borrows 时出现别名违例），
// Miri 在该次调用时报告 Undefined Behavior，整次运行不通过；若入口 panic，catch_unwind 返回 Err。
// 该观察不依赖调度：official-deterministic 与 default-strict 两个配置下预期相同。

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
