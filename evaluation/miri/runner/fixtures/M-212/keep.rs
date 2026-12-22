// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，读到的向量被丢弃，
// 外部只能观察修复后的入口能否在官方配置（不带参数，默认启用 Stacked Borrows）下重复完成。
// 若掩码读取仍在未对齐的指针上以要求对齐的读法进行，Miri 报告
// accessing memory with alignment 1, but alignment 4 is required 并中止进程，该测试失败。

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
