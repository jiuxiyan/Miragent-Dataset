// 新增独立检查（structural 范围）。核心操作（由 u8 字节经 transmute 产生一个 bool 值，再把它与
// black_box(true) 做相等比较）全部在 main 里完成，比较结果被 `let _x` 丢弃，外部只能观察修复后的入口
// 能否重复完成。若入口仍把字节 2 重解释成 bool 并拿它做比较，Miri 在 official-checks-disabled 下于比较处
// 报告 interpreting an invalid 8-bit value as a bool，在 default-strict 下于 transmute 处报告
// constructing invalid value，该测试都会失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：official-checks-disabled 与 default-strict 两个配置下预期相同。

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
