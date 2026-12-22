// 新增独立检查（structural 范围）。程序没有 main 之外的接口，原题把 offset_from 的结果丢弃，
// 只能观察修复后的入口能否重复完成；若入口 panic（例如对距离的断言失败）或仍触发 Miri 诊断，
// 对应的调用不算完成。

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
