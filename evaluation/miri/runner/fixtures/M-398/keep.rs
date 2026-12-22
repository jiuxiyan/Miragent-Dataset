// 新增独立检查（structural 范围）。原版 f 没有参数，每一次调用都往返回位置写 0、返回无效的 `NonZero<u32>`，
// main 只有调用 f 这一条路径，没有可供双端正对照的合法输入；这两项只在参考端运行，观察修复后的入口能否
// 重复完成，以及 f 的返回值是否有效。
// 若 f 仍返回 0，Miri 在返回值交给调用方时报告 constructing invalid value，调用 main 的测试与直接调用 f 的
// 测试都被 Miri 的诊断中止；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：default-strict 与官方参数相同。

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

// 观察 2：f 返回有效的 `NonZero<u32>`，即内部整数非零
#[test]
fn keep_f_returns_valid_nonzero() {
    let is_nonzero = f().get() != 0;
    __miragent_observe("obs2", is_nonzero, true, false);
}
