// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若指针运算仍发生在 Box 释放之后、或偏移量越界，Miri 报告 Undefined Behavior；
// 若保留了末尾的 panic!，main 以 panic 结束；若留下未释放的堆分配，Miri 报告 memory leaked。
// 该观察不依赖是否开启对齐检查、Stacked Borrows 与有效性检查，两个配置下预期相同。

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
