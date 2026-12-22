// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若入口仍以超出 i128 范围的操作数调用 float_to_int_unchecked（或它的标准库包装方法
// to_int_unchecked），Miri 报告 Undefined Behavior，该测试失败。
// 该观察不依赖解释器配置：default-strict 与官方目标的解释器配置相同。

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
