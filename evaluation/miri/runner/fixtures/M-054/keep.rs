// 新增独立检查（structural 范围）。程序没有 main 之外的接口，加载结果被丢弃，
// 只能观察修复后的入口能否重复完成：main 若仍在只读内存上做非 Relaxed 的原子 load，
// Miri 在第一次调用时就报告 UB；若入口 panic，catch_unwind 返回 Err。
// 程序单线程、没有堆分配，不涉及线程调度与内存泄漏。
// 该观察不依赖调度：official-no-stacked 与 default-strict 两个配置下预期相同。

// 观察 1：入口连续调用 8 次都不 panic、不触发 Miri 诊断
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
