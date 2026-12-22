// 新增独立检查（structural 范围）。程序没有 main 之外的接口，realloc 的返回值被丢弃，
// 分配的块在释放后不可访问，只能观察修复后的入口能否重复完成。
// 若入口对已释放的块 realloc，Miri 立即报告 UB；若入口泄漏内存，Miri 在进程结束时报告 memory leaked；
// 若入口内的自检断言失败，main panic。这些都会使该测试失败。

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
