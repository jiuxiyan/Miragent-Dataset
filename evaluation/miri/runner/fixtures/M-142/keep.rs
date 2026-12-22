// 新增独立检查（structural 范围）。核心操作（取 f 的函数指针并经该指针调用）在 main 内完成，
// 调用结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若调用时函数指针仍不指向任何函数（仍按非 0 字节偏移），Miri 在调用处报告 Undefined Behavior，
// 测试进程随之中止。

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
