// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，
// 加载结果 _val 被丢弃，外部只能观察修复后的入口能否重复完成。
// 若候选仍在写入使共享引用失效之后再从内存加载它（或有其他非法访问），
// Miri 报告 Undefined Behavior 并中止进程，该测试失败；若入口 panic，该次调用不计入。
// 该观察不依赖借用模型：stack-no-validation 与 tree-no-validation 两个配置下预期相同。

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
