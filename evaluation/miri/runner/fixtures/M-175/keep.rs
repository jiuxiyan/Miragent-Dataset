// 新增独立检查（structural 范围）。程序没有 main 之外的接口，转换结果被丢弃，
// 只能观察修复后的入口能否重复完成。若传给 intrinsic 的操作数仍在它的有定义域外
// （NaN、无穷或截断后超出 u128 范围，包括原来的 2^128），Miri 报告
// Undefined Behavior（`float_to_int_unchecked` intrinsic called on ... which cannot be
// represented in target type `u128`），该测试都会失败；入口 panic 同样计为未完成。
// 该观察不依赖解释器配置。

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
