// 新增独立检查（structural 范围）。核心操作全部在 main 的函数体内完成，三次读取得到的值
// 都被丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍在派生引用被经 x 的读取冻结之后继续经它写入，Miri 报告 Tree Borrows 的
// Undefined Behavior，该次调用不会正常完成，本测试失败。
// 该观察不依赖配置：tree-borrows 与官方目标是同一解释器配置，预期相同。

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
