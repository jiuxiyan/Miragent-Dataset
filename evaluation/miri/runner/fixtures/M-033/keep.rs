// 新增独立检查（structural 范围）。核心操作全部在 main 的 unsafe 块里完成，
// 读取结果 _val 被丢弃，外部只能观察修复后的入口能否重复完成。
// 若候选仍在第二个可变引用派生或经它写入之后继续使用第一个可变引用（或有其他非法访问），
// Miri 报告 Undefined Behavior 并中止进程，该测试失败；若入口 panic，该次调用不计入。
// 该观察不依赖借用模型：stacked-borrows 与 tree-borrows 两个配置下预期相同。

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
