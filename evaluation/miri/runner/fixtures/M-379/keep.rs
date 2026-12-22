// 新增独立检查（structural 范围）。核心操作（经 *const u16 读取一个 u16）全部在 main 的循环体里完成，
// 读取结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍经对齐 1 的指针读取 u16，Miri 报告 accessing memory based on pointer with alignment 1,
// but alignment 2 is required，该测试失败。这条检查属于访问时的对齐检查，与有效性验证、Stacked Borrows 无关，
// official-no-validation-no-stacked 与 default-strict 两个配置下预期相同。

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
