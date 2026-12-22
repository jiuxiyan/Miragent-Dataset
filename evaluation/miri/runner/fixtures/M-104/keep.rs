// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 线程 2 读到的值随 JoinHandle 被丢弃，数据 a 是 main 的局部变量并在返回时销毁，
// 外部只能观察修复后的入口能否重复完成。
// 若线程 2 的读取没有与同一次调用中线程 1 的写入建立 happens-before，Miri 报告数据竞争；
// 若后一次调用读到前一次留下的同步状态后去读取数据，同样被报告为数据竞争。
// 这些都会使该测试失败。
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
