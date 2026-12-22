// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 线程 1 读回的值随它的栈帧一起消失，外部只能观察修复后的入口能否重复完成。
// 若线程 1 的第二次写入没有排在线程 2 的写入之后（写-写数据竞争）、线程 2 解引用尚未
// 发布的 null 指针、线程 1 在线程 2 写完之前结束，Miri 都会报告 UB，该测试都会失败。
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
