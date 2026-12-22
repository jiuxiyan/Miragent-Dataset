// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若偏移仍然越界，Miri 报告 in-bounds pointer arithmetic failed；
// 若保留了无条件的 panic! 哨兵，main 以 panic 结束。
// 官方配置不带任何 Miri 参数，default-strict 与它是同一配置。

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
