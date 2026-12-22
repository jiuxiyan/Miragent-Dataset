// 新增独立检查（structural 范围）。核心操作（对派生自存活分配的指针做一次非零偏移）全部在 main 的
// unsafe 块里完成，偏移结果只在 main 内部使用，程序没有输出、返回值或 main 之外的函数，
// 外部只能观察修复后的入口能否重复完成。
// 若指针运算仍在不派生自分配的整数指针上做非零偏移，或偏移结果越出分配，Miri 报告 UB 并中止；
// 若 Box 的分配没有在 main 返回前释放，Miri 在进程结束时报告 memory leaked。这些都会使该测试失败。
// 该观察不依赖是否开启 permissive provenance：permissive 与 default-strict 下预期相同。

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
