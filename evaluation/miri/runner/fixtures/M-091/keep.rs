// 新增独立检查（structural 范围）。程序没有 main 之外的接口，两次写入的结果只留在 main 的
// 局部变量 a 里，main 返回后不可访问，只能观察修复后的入口能否重复完成。若入口仍有数据竞争
// 或违反借用规则，Miri 报告 Undefined Behavior；若线程结束后仍访问已销毁的局部变量，Miri
// 报告 use-after-free。这些都会使该次运行被拒绝。该观察不依赖调度：official-deterministic
// 与 default-strict 两个配置下预期相同。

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
