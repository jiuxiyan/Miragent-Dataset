// 新增独立检查（structural 范围）。程序没有 main 之外的接口，减法结果被丢弃，
// 只能观察修复后的入口能否重复完成。若 unchecked_sub 的差仍低于 u32::MIN，Miri 报告
// Undefined Behavior（arithmetic overflow in `unchecked_sub`）；改用普通减法而差仍越界、
// 或带检查的减法在 None 分支上 panic 时是 panic。这些情况该测试都失败。
// 该观察不依赖任何 Miri 选项。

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
