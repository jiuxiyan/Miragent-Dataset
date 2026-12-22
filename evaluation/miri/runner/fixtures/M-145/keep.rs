// 新增独立检查（structural 范围）。程序只有一个 main：复制结果写在局部数组 data 里，
// 随 main 返回丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍以重叠区间调用 copy_nonoverlapping，Miri 报告 Undefined Behavior 并中止进程
//（std::ptr 的封装在本评测器的构建下落到同一条诊断）；
// 若复制越出 data，Miri 报告越界访问。这些都会使该测试失败。
// 预期值由「入口应正常完成」推出，不依赖任何运行结果。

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
