// 新增独立检查（structural 范围）。核心操作全部在 main 内部的三个线程闭包里完成，
// 线程 3 的读取结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若读取没有与另一线程的写入排序，Miri 报告数据竞争；若有线程未被 join，Miri 报告
// 死锁，该测试都会失败。
// 该观察不依赖调度，也不依赖读取线程读到的同步状态：official-deterministic 与
// default-strict 两个配置下预期相同。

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
