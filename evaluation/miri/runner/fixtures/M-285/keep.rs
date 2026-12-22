// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若候选仍在共享引用被弹出借用栈之后经它读取，Miri 报告 Stacked Borrows 的 Undefined Behavior，
// 该测试失败。该观察不依赖任何运行结果：default-strict 与官方目标是同一解释器配置。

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
