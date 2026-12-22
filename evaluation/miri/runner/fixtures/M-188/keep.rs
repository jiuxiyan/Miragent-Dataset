// 新增独立检查（structural 范围）。核心操作（对两个指针求字节距离）全部在 main 的 unsafe 块里完成，
// 结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若仍有不派生自同一分配的指针参与 offset_from 系列的距离运算，Miri 报告 Undefined Behavior；
// 若无符号变体的方向弄反，前提检查失败会使进程中止，该测试都会失败。
// 该观察不依赖配置：default-strict 下预期相同。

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
