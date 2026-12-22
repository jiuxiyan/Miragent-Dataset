// 新增独立检查（structural 范围：程序没有 main 之外的接口，写入的缓冲区随 main 返回而丢弃，
// 只能观察入口完成性）。
// 若入口仍向只读的字节串字面量写入，Miri 报告 writing to alloc.. which is read-only；
// 若入口留下未释放的堆分配，Miri 在进程结束时报告 memory leaked。该测试都会失败。
// 该观察不依赖配置：official-no-stacked 与 default-strict 下预期相同。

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
