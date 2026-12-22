// 新增独立检查（structural 范围）。核心写入发生在 main 内部的嵌套函数 write_second 里，
// 写入的是 main 局部的 UnsafeCell，结果随 main 返回而丢弃，外部只能观察修复后的入口
// 能否重复完成。若写入仍是对受保护引用的外部写入，Miri 报告 Undefined Behavior，
// 该测试失败。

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
