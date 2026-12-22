// 新增独立检查（structural 范围）。程序没有 main 之外的接口，x 的值与经原始指针读到的值都留在 main 内部，
// 只能观察修复后的入口能否重复完成；main 自带的断言不成立时会 panic，这里计为未完成。
// 若入口泄漏内存，Miri 会在进程结束时报告。

// 观察 1：入口连续调用 8 次都正常返回
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
