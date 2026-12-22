// 新增独立检查（M-062，structural 范围）。核心操作（经裸指针投影元组字段）全部写在 main 里，
// 读到的字段值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍对已释放的分配做投影，Miri 报告 Undefined Behavior；若 Box 的所有权被交出去而没有收回
// （例如 into_raw 之后没有 from_raw），Miri 在进程结束时报告 memory leaked，该测试都会失败。
// 该观察不依赖是否开启合法性检查与 Stacked Borrows：official-weakened 与 default-strict 下预期相同。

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
