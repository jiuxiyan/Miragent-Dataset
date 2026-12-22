// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 写入的结果留在 main 的局部变量里被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍有数据竞争，Miri 报告 Data race detected；若入口 panic，catch_unwind 返回 Err；
// 若入口泄漏内存，Miri 在进程结束时报告 memory leaked。这些都会使该测试失败。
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
