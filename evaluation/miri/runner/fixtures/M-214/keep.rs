// 新增独立检查（structural 范围）。掩码存储与缓冲区都在 main 的局部作用域里，写入结果
// 没有外部可观察的出口，只能观察修复后的入口能否重复完成。
// 若写入仍经未对齐（或越出缓冲区）的地址，Miri 会报告 Undefined Behavior 并中止；若入口
// panic，catch_unwind 捕获后该次不计入。该测试在 default-strict 下运行。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
