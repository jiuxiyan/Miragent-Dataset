// 新增独立检查（structural 范围）。核心操作全部在 main 的函数体内完成，读取得到的值
// 被丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍经共享引用派生的只读裸指针写入，或经已被写入弹出借用栈的引用读取，
// Miri 报告 Stacked Borrows 的 Undefined Behavior，该次调用不会正常完成，本测试失败。
// 官方配置与 default-strict 都不带 Miri 参数（Stacked Borrows 开启），该观察在两者下预期相同。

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
