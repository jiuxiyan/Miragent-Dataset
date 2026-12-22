// 新增独立检查（structural 范围）。核心操作（经裸指针写入 0）是 main 里唯一的一条语句，
// 写入的结果只存在于 main 的局部存储里，外部只能观察修复后的入口能否重复完成。
// 若写入仍落在空指针上，Miri 报告 null pointer 访问并中止进程，该测试无法通过；
// 若 main 自带的核对断言失败，panic 被 catch_unwind 捕获后计入的完成次数少 1。
// 该观察不依赖配置：default-strict 与官方参数相同，预期相同。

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
