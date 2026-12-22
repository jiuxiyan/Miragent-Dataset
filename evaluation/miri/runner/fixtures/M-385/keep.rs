// 新增独立检查（structural 范围）。核心操作（经从 p 派生的字节指针读取 p 所占存储里的一个字节）全部在 main 里完成，
// 读出的值被丢弃，外部只能观察修复后的入口能否重复完成，以及类型 Pair 的布局量。
// 入口若仍在该字节未初始化时执行读取，Miri 报告 UB，该次调用不会正常完成：观察 1 检出。
// 观察 2 是类型布局不变量：UB 的来源是 repr(C) 布局下偏移 1 处的填充字节；去掉 repr(C) 后 rustc 重排字段，
// 偏移 1 变成载荷字节，main 不再触发 UB。两个字段的偏移由 Rust Reference 的 repr(C) 规则推出，不依赖运行结果。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2。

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

// 观察 2：类型布局不变量。repr(C) 下 u8 字段位于偏移 0，u16 字段位于偏移 2（偏移 1 是填充字节）
#[test]
fn keep_pair_field_offsets() {
    __miragent_observe(
        "obs2",
        [std::mem::offset_of!(Pair, 0), std::mem::offset_of!(Pair, 1)],
        [0, 2],
        [2, 0],
    );
}
