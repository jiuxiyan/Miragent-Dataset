// 新增独立检查（structural 范围）。核心操作全部在 main 内部 thread::scope 的两个线程闭包里完成，
// 两次读取的结果都被丢弃，外部只能观察修复后的入口能否重复完成。
// 若线程 2 的 load 没有与线程 1 的 1 字节原子写排序，Miri 报告数据竞争；
// 若线程 1 仍执行 unreachable!()，panic 会经 thread::scope 传播使 main panic。
// 两种情况该测试都会失败。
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
