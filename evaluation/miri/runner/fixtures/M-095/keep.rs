// 新增独立检查（structural 范围）。核心操作全部在 main 及其线程闭包里完成，
// val 的最终数值只用于 main 末尾的断言，外部只能观察修复后的入口能否重复完成。
// 若 val 的初始化没有与线程的非原子写入定序，Miri 报告数据竞争；
// 若线程写入的值不对，main 末尾的断言 panic。这些都会使该测试失败。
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
