// 新增独立检查（structural 范围）。核心操作（经 *const u8 按字节读取 MaybeUninit<Box<[u8]>> 所占存储里的值）
// 全部在 main 里完成，读出的字节只在 main 里用于断言与条件打印，外部只能观察修复后的入口能否重复完成。
// 入口若仍在有字节未初始化时执行读取，Miri 报告 UB，该次调用不会正常完成；若 main 里的前缀断言失败，
// 该次调用 panic：两种情况该观察都检出。
// 该观察不依赖检查是否开启：default-strict 与官方目标的参数相同。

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
