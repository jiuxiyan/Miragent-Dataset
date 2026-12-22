// 新增独立检查（structural 范围）。核心操作（取得函数指针并经它调用）全部在 main 内完成，
// 原版的调用结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍经一个不指向任何函数的指针调用，Miri 在调用处报告 Undefined Behavior 并中止进程，
// 该测试失败。
// 该观察不依赖值校验是否开启：official-no-validation 与 default-strict 两个配置下预期相同。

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
