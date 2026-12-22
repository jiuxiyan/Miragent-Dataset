// 新增独立检查（structural 范围）。核心操作 simd_reduce_any 写在 main 的 unsafe 块里，
// 归约结果被丢弃或只用于 main 内部的断言，外部只能观察修复后的入口能否重复完成。
// 若入口把不是全 0 / 全 1 比特的 lane 交给 simd_reduce_any，Miri 报告 Undefined Behavior 并中止；
// 若入口 panic，catch_unwind 捕获后该次调用不计入完成数。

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
