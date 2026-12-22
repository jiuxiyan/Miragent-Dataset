// 新增独立检查（structural 范围）。核心操作（对 f32 值调用 float_to_int_unchecked 转成 u32）
// 全部在 main 里完成，转换结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若传给 intrinsic 的操作数仍在它的有定义域外（NaN、无穷或截断后超出 u32 范围），
// Miri 报告 float_to_int_unchecked 的 UB，该测试失败；main panic 同样使它失败。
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
