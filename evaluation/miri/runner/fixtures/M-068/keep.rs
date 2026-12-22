// 新增独立检查（structural 范围）。原题除 main 外没有接口：经双层间接取到的地址被丢弃，
// 外部只能观察修复后的入口能否重复完成。若槽位里的引用仍然悬垂，物化它时 Miri 报告
// constructing invalid value；若修复引入的堆分配没有释放，Miri 在进程结束时报告 memory leaked。
// 这些都会中止进程，该测试都会失败。
// 该观察不依赖配置：official-no-stacked 与 default-strict 两个配置下预期相同。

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
