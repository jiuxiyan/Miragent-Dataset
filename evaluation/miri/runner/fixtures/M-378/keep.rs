// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若入口仍经未对齐的指针做要求对齐的加载，Miri 报告对齐违例并中止；若入口 panic，
// catch_unwind 捕获后该次不计入。两种情况该测试都会失败。
// 该观察不依赖配置：official-no-validation-no-stacked 与 default-strict 下预期相同。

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
