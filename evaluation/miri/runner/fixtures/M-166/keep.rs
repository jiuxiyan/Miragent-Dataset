// 新增独立检查（structural 范围：程序没有 main 之外的接口，转换结果被丢弃，
// 外部只能观察修复后的入口能否重复完成）。
// 若转换的操作数仍在该 intrinsic 的有定义域外（或为 NaN、无穷），Miri 报告
// `float_to_int_unchecked` intrinsic called on ... which cannot be represented，
// 该测试都会失败。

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
