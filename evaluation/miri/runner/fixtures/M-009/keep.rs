// 新增独立检查（structural 范围）。程序没有 main 之外的接口，x 与 Box 都是 main 的局部变量，
// 只能观察修复后的入口能否重复完成；若入口仍把指向栈变量的引用伪造成 Box 再 drop，
// Miri 会报告 UB（官方配置下是用堆释放操作释放栈变量内存；default-strict 下更早，在 Box 实参重标处），
// 若入口留下未释放的堆分配，Miri 会在进程结束时报告 memory leaked。
// 该观察不依赖检查器：official-no-validation-no-stacked 与 default-strict 两个配置下预期相同。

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
