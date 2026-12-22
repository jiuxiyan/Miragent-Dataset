// 新增独立检查（structural 范围）。核心操作（取得 f 的函数指针并经它调用）全部在 main 里完成，
// 调用结果被丢弃，外部只能观察修复后的入口能否重复完成。若 main 仍对函数指针（或由它转换得到的
// 数据指针）做读取，Miri 在读取处报告 Undefined Behavior 并中止；若 main panic（如原题末尾的 panic!），
// catch_unwind 返回 Err。该测试都会失败。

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
