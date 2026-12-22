// 新增独立检查（structural 范围）。核心操作（经裸指针重建 Box 并释放）全部写在 main 里，
// 释放的数值结果不可观察，外部只能观察修复后的入口能否重复完成。
// 若入口把悬垂指针交给 Box::from_raw，Miri 报 pointer not dereferenceable；
// 若重建后不释放，Miri 在进程结束时报告 memory leaked。这些都会使该测试失败。
// 该观察不依赖借用模型：stack-no-validation 与 tree-no-validation 两个配置下预期相同。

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
