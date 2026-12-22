// 新增独立检查（structural 范围）。核心操作全部在 main 的函数体内完成：主线程经裸指针读到的值被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若主线程的读取仍与新线程里的可变重借用没有 happens-before 关系，Miri 报告数据竞争，该次调用不会正常完成，
// 本测试失败；若 main 在新线程结束前返回，新线程的访问落在已失效的栈帧上，同样被 Miri 拒绝。
// 该观察不依赖调度：official-deterministic 与 default-strict 两个配置下预期相同。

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
