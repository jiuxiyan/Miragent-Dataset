// 新增独立检查（structural 范围）。程序没有 main 之外的接口，漏斗左移的结果被丢弃，
// 只能观察修复后的入口能否重复完成。若移位量仍不小于位宽，Miri 报告
// Undefined Behavior: `assume` called with `false`，运行被中止；入口 panic 同样计为未完成。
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
