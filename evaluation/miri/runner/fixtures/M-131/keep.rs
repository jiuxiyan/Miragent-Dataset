// 新增独立检查（M-131，structural 范围）。核心操作是 main 内经函数指针对 f 的调用：f 是 main 的嵌套函数，
// 调用结果只在 main 内部使用，main 没有输出或返回值，外部只能观察修复后的入口能否重复完成。
// 若 main 仍以不匹配的签名经函数指针调用 f，Miri 报告 calling a function whose parameter #1 has type ...
// passing argument of type ... 的诊断；若 main panic（例如断言失败），catch_unwind 返回 Err。该测试都会失败。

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
