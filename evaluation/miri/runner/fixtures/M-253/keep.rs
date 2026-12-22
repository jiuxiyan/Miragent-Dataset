// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若入口仍从没有来源的整数副本里读出引用，Miri 报告 Undefined Behavior（dangling reference）
// 并中止进程；若读出的值与候选自己的断言不符则 panic。该测试都会失败。
// default-strict 与官方是同一解释器配置（不带参数），预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
