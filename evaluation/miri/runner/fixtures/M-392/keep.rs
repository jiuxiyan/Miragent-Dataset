// 新增独立检查（structural 范围）。核心操作（经裸指针解引用读出 Vec 缓冲区里的一个字节）全部在 main 里完成，
// 读出的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 入口若仍在字节未初始化时执行这次读取，Miri 报告 UB，该次调用不会正常完成：该观察检出。
// 该观察不依赖 Stacked Borrows 是否开启：official-no-stacked 与官方目标的参数相同，default-strict 更严。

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
