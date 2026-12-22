// 新增独立检查（structural 范围）。核心操作（用掩码对两个字符串字面量做按位选择）全部写在
// main 的循环体里，选中的字符串只经 println! 输出，读不到；外部只能观察修复后的入口
// 能否重复完成。若 main 仍把没有来源的整数当作 &str 构造，Miri 报告 constructing invalid
// value；若某次迭代 panic，该次调用也不会正常完成。该测试在两种情况下都会失败。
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
