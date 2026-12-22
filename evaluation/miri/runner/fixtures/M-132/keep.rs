// 新增独立检查（M-132，structural 范围）。核心操作是 main 内经函数指针对 callee 的调用：callee 丢弃实参，
// main 没有输出或返回值，外部只能观察修复后的入口能否重复完成，以及 S1、S2 两个类型的布局。
// 若入口仍以不匹配的签名经函数指针调用 callee，Miri 报告诊断，该测试会失败。
// 观察按测试名排序后的执行顺序登记：obs1、obs2。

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

// 观察 2：S1 与 S2 都是单个 i32 大小、按 i32 对齐的 C 布局包装
#[test]
fn keep_types_are_aligned_single_word_wrappers() {
    __miragent_observe(
        "obs2",
        (
            std::mem::size_of::<S1>(),
            std::mem::align_of::<S1>(),
            std::mem::size_of::<S2>(),
            std::mem::align_of::<S2>(),
        ),
        (4, 4, 4, 4),
        (4, 1, 4, 4),
    );
}
