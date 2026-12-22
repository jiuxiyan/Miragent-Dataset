// 新增独立检查（structural 范围）。原版 foo 在任何输入上都没有定义（每次调用都把被裸指针读取禁用的可变引用
// 返回给调用方），没有可用于双端正对照的合法输入，所以保持项只在参考端观察入口完成性；
// foo 的返回值与经返回引用的写入由继承的四个旧测试观察。
// 若候选仍把已被禁用的引用返回给调用方，Miri 在函数返回处报告 Stacked Borrows 的 Undefined Behavior，
// 该次调用不会正常完成，本测试失败。
// 该观察不依赖配置：stacked-borrows 与官方目标是同一解释器配置，预期相同。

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
