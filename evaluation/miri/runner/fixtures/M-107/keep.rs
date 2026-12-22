// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 写入的结果留在 main 的局部变量里，从未被读取或输出，外部只能观察修复后的入口
// 能否重复完成。若两次写入之间仍没有 happens-before 关系，Miri 报告数据竞争；
// 若两个线程同时持有指向同一位置的 &mut，开启 Stacked Borrows 的配置下
// 派生 &mut 的 retag 写入与另一线程的访问构成数据竞争，Miri 同样报告。
// 这些都会使该测试失败。该观察不依赖调度：official-deterministic 与
// default-strict 两个配置下预期相同。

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
