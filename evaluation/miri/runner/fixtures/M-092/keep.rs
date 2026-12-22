// 新增独立检查（structural 范围）。核心操作（两次对 static mut V 的非原子写、
// 原子发布与观察）全部在 main 及其线程闭包里完成，写入结果被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若两次写入之间仍没有 happens-before，Miri 报告 Data race detected；
// 若主线程把旧值 0 当作观察结果（单次 Relaxed 读取加断言），断言失败而 panic。
// 这两种情况该测试都会失败。
// 该观察不依赖调度与弱内存的随机选择：official-deterministic 与 default-strict
// 两个配置下预期相同。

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
