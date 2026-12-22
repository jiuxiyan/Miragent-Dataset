// 新增独立检查（structural 范围）。原题除 main 外没有接口，商被丢弃，外部只能观察入口完成性。
// 若 main 仍以有余数（或除数为零）的操作数调用 exact_div，Miri 报告 undefined behavior 并中止；
// 若 main panic，catch_unwind 返回 Err。两种情况都会使该测试失败。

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
