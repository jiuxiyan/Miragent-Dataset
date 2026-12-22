// 新增独立检查（structural 范围）。程序没有 main 之外的接口，重分配得到的块在释放后不可访问，
// 只能观察修复后的入口能否重复完成；若入口泄漏内存（没有释放重分配得到的块），Miri 会在进程结束时报告，
// 若入口触发 UB（布局不匹配、访问重分配前的旧指针、以不匹配的布局释放），Miri 会立即报告。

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
