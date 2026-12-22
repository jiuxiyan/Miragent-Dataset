// 新增独立检查（structural 范围）。核心操作（经裸指针把 u16 值 2 写进 3 字节缓冲区）全部在 main 里完成，
// 缓冲区是 main 的局部变量、写入结果只被打印到标准输出，外部只能观察修复后的入口能否重复完成。
// 若入口仍经对齐不足或没有来源的指针写入，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
// 该观察只依赖每个程序都有的 main，不引用任何其他名字。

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
