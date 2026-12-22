// 新增独立检查（structural 范围）。程序没有 main 之外的接口，写入的字节与释放的结果都被丢弃，
// 只能观察修复后的入口能否重复完成；若入口仍经写入已失效的指针释放，Miri 会立即报告
// tag does not exist in the borrow stack，若入口重复释放或泄漏内存，Miri 同样会报告。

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
