// 新增独立检查（structural 范围）。核心操作（一次 i8 左移）内联在 main 的 unsafe 块里，
// 结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若仍以不小于 8 的移位量调用 unchecked_shl，Miri 报告 overflowing shift；
// 若改用 << 运算符而移位量越界，溢出检查使 main panic。这两种情况该测试都会失败。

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
