// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，读出的值只被 main 的最后一条语句使用，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍经失去来源的指针读取，Miri 报告 Undefined Behavior（no provenance）并中止进程，该测试失败。
// 该观察不依赖对齐、借用与取值检查是否开启：official-checks-disabled 与 default-strict 两个配置下预期相同。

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
