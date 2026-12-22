// 新增独立检查（structural 范围）。核心操作（分配 32 字节的块、经裸指针写入、比较两个 16 字节切片、释放）
// 全部在 main 的 unsafe 块里完成，比较结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 入口若仍在块内字节未初始化时执行比较，Miri 报告 UB，该次调用不会正常完成：该观察检出。
// 入口若没有释放块，Miri 在进程结束时报告 memory leaked：该观察同样检出。
// 该观察不依赖是否开启 -Zmiri-disable-validation：official-weakened 与 default-strict 下预期相同。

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
