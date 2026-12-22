// 新增独立检查（structural 范围）。程序没有 main 之外的接口，simd_funnel_shr 的结果被丢弃，
// 只能观察修复后的入口能否重复完成。若移位量向量的某条 lane 不在 0..32 内（32 及以上或负值），
// Miri 报告 Undefined Behavior: overflowing shift in `simd_funnel_shr`，测试进程被该诊断中止；
// 若入口 panic，该次调用不算完成。这些都会使该测试失败。该观察不依赖任何 Miri 选项。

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
