// 新增独立检查（structural 范围）。核心操作（两个线程经同一个裸指针对 main 局部变量 a 的
// 非原子读取与非原子写入）全部在 main 内部的两个线程闭包里完成，读到的值在线程内被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍有数据竞争，Miri 报告 Undefined Behavior: Data race detected；
// 若线程结束后仍访问已销毁的 a，Miri 报告 use-after-free。这些都会使该测试失败。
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
