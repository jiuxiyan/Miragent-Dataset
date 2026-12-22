// 新增独立检查（structural 范围）。程序没有 main 之外的接口：读出的字节与打印都只在 main 内部，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍在填充字节未初始化时读取，Miri 报告 UB，该次调用不会正常完成；
// 若载荷字节的断言失败，该次调用 panic。该测试都会失败。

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
