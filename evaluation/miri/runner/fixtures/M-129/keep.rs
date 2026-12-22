// 新增独立检查（M-129，structural 范围）。核心操作是 main 内经函数指针对 f 的调用：f 丢弃实参，
// main 没有输出或返回值，外部只能观察修复后的入口能否重复完成，以及 S、A 两个类型的布局。
// 若入口仍以不匹配的签名经函数指针调用 f，或在别处有未定义行为，Miri 报告诊断，该测试都会失败。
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

// 观察 2：S 与 A 各占四个 i32 字
#[test]
fn keep_types_occupy_four_words() {
    __miragent_observe(
        "obs2",
        (std::mem::size_of::<S>(), std::mem::size_of::<A>()),
        (16, 16),
        (32, 16),
    );
}
