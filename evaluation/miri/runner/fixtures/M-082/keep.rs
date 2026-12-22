// 新增独立检查（structural 范围）。程序没有 main 之外的接口，AtomicUsize 是 main 的局部量，
// 读取到的值与写入的值都不可观察，只能观察修复后的入口能否重复完成；
// 若入口触发数据竞争或其他 UB，Miri 会立即报告，若入口泄漏内存，Miri 会在进程结束时报告。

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
