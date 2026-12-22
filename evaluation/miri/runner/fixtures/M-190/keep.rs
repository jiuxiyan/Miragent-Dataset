// 新增独立检查（structural 范围）。程序没有 main 之外的接口，距离计算的结果只在 main 内部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍以地址较小的指针为起点调用 ptr_offset_from_unsigned，Miri 报告 Undefined Behavior，该测试失败。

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
