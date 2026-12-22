// 新增独立检查（structural 范围：程序没有 main 之外的接口，转换结果被丢弃，只能观察入口完成性）。
// 若操作数仍不在 float_to_int_unchecked 的有定义域内（NaN、无穷，或截断后超出 i32 范围），
// Miri 报告 Undefined Behavior 并中止，该测试失败。
// 该观察不依赖解释器配置。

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
