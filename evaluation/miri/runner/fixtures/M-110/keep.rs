// 新增独立检查（structural 范围）。核心操作（得到 vtable 与类型匹配的宽指针，再向上转型为
// *const dyn Debug）全部在 main 里完成，转型的结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍构造 vtable 不匹配的宽指针，Miri 报告 constructing invalid value，该测试失败。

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
