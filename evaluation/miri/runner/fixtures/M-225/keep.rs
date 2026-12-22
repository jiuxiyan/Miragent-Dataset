// 新增独立检查（structural 范围）。程序没有 main 之外的接口，unchecked_shl 的结果被丢弃，
// 只能观察修复后的入口能否重复完成。若移位量为负或不小于 i8 的位宽 8，Miri 报告
// Undefined Behavior（overflowing shift in `unchecked_shl`）；改用 << 运算符而移位量仍越界时
// 是 panic。两种情况该测试都失败。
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
