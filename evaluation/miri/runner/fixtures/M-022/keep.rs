// 新增独立检查（structural 范围）。核心操作全部写在 main 里：由引用派生裸指针、
// 经裸指针写入、经引用读回，读回的值 _x 被丢弃，外部只能观察修复后的入口能否重复完成。
// 若候选仍经只继承共享引用只读权限的指针写入，Miri 报告 Undefined Behavior 并中止进程，
// 该测试失败；若入口 panic，该次调用不计入。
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
