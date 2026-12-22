// 新增独立检查（structural 范围）。核心操作（两个线程经同一个裸指针写同一个 AtomicUsize）
// 全部在 main 内部的线程闭包里完成，写入结果只存在于 main 的局部变量中，
// 外部只能观察修复后的入口能否重复完成。
// 若两个线程的写入之间仍没有 happens-before 关系，Miri 报告数据竞争；
// 若线程 panic，join 的 unwrap 在 main 内展开。这些都会使该测试失败。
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
