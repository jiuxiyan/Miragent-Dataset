// 新增独立检查（structural 范围）。核心操作全部在 main 里完成：future 及其状态都是
// main 的局部量，轮询结果只在 main 里参与断言，外部只能观察修复后的入口能否重复完成。
// 若第二次轮询仍经已失效（被共享引用冻结）的引用写入，Miri 报告 Undefined Behavior
// 并中止进程；若任一轮询的结果不是 Pending，main 里的 assert_eq! panic。该测试都会失败。
// 该观察不依赖调度或输入：stacked-borrows 与 tree-borrows 两个配置下预期相同。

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
