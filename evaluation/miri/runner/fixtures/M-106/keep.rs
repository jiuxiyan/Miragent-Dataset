// 新增独立检查（structural 范围）。核心操作全部在 race 内部的线程闭包里完成，
// 读取结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若读取线程没有被等待，它对 local 的读取与 race 返回时的栈帧释放构成数据竞争，
// Miri 报告 UB，该测试失败；读取若落到释放之后同样被 Miri 拒绝。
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
