// 新增独立检查（structural 范围）。程序没有 main 之外的接口，共享位置的最终值留在
// main 的局部变量里随返回而消失，只能观察修复后的入口能否重复完成。
// 若两次写入没有排序，Miri 报告数据竞争；若入口泄漏内存，Miri 在进程结束时报告。
// 该观察不依赖调度：official-deterministic 与 default-strict 两个配置下预期相同。

// 观察 1：入口连续调用 8 次都不 panic
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
