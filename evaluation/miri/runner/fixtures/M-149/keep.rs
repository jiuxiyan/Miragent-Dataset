// 新增独立检查（structural 范围）。原题只有一个 main，按位或的结果在 main 里被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍以重叠的操作数调用 disjoint_bitor，Miri 报告 Undefined Behavior
//（`assume` called with `false`）并中止进程；若入口 panic，catch_unwind 捕获后该次不计入。
// 两种情况都会使该测试失败。预期值由「入口应正常完成」推出，不依赖任何运行结果。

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
