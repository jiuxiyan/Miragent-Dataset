// 新增独立检查（structural 范围）。核心操作（字段初始化与整体赋值）全部在 main 的 mir! 块里完成，
// 整体赋值的结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若整体赋值仍直接读取目标自身的字段（右值与目标局部重叠），Miri 在该语句报告
// `copy_nonoverlapping` called on overlapping ranges 并中止运行，该测试失败。
// 该观察不依赖借用模型：default-strict 下预期相同。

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
