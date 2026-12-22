// 新增独立检查（structural 范围）。原题的全部操作都在 main 里，交换结果被丢弃，
// 外部只能观察修复后的入口能否重复完成。若仍在重叠的位置上调用要求不重叠的交换操作，
// Miri 报告 UB 并中止，该测试失败。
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
