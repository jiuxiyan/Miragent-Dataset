// 新增独立检查（structural 范围：程序没有 main 之外的接口，读到的值在 main 内被丢弃，
// 只能观察入口完成性）。
// 修复后的 main 经复制得到的指针读取时，读出的引用值必须带有来源；若仍经没有来源的
// 引用值读取，Miri 报告 constructing invalid value 并中止进程，该测试失败。
// 该观察不依赖配置：default-strict（与官方配置相同）下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
