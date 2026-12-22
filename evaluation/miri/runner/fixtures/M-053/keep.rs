// 新增独立检查（structural 范围）。程序没有 main 之外的接口，compare_exchange 的返回值
// 只在 main 内消费，只能观察修复后的入口能否重复完成：main 若仍在只读内存上做原子读-改-写，
// Miri 在第一次调用时就报告 UB；若比较成功而 unwrap_err panic，catch_unwind 返回 Err。
// 该观察不依赖别名模型：official-no-stacked 与 default-strict 两个配置下预期相同。

// 观察 1：入口连续调用 8 次都不 panic、不触发 Miri 诊断
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
