// 新增独立检查（structural 范围）。原题的全部操作（分配、释放）都内联在 main 里，
// 没有返回值或输出，外部只能观察修复后的入口能否重复完成。
// 若入口仍以不匹配的布局释放、重复释放或释放无效指针，Miri 报告 UB；
// 若入口从不释放分配出的内存块，Miri 在进程结束时报告 memory leaked。
// 这些都会使本测试失败。该观察不依赖额外参数：default-strict 下预期相同。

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
