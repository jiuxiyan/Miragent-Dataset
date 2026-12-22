// 新增独立检查（structural 范围）。核心操作（由 Human 值经 transmute 重解释出目标类型的值）全部在 main 里完成，
// 结果被 `let _x` 丢弃，外部只能观察修复后的入口能否重复完成，以及候选自己的 Human 类型的布局。
// 若入口仍把 Human 转换成 `!`，Miri 报告 entering unreachable code（official-no-validation）或
// constructing invalid value（default-strict），该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：official-no-validation 与 default-strict 两个配置下预期相同。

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

// 观察 2：Human 的布局不由那次转换决定：单元结构体大小为 0、对齐为 1
#[test]
fn keep_human_layout() {
    let layout = (std::mem::size_of::<Human>(), std::mem::align_of::<Human>());
    __miragent_observe("obs2", layout, (0, 1), (0, 8));
}
