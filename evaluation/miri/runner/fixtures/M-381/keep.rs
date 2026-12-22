// 新增独立检查（structural 范围）。核心操作（由数组首元素地址派生 *const u32，再经它完成一次读取访问）
// 全部在 main 的循环体里，得到的引用被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍由未对齐的指针建立引用或读取，Miri 报告未对齐的诊断并中止；
// 若入口 panic，catch_unwind 捕获后该次不计入。该观察不依赖栈帧布局：
// official-no-stacked 与 default-strict 两个配置下预期相同。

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
