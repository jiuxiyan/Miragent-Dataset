// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// main 仍经共享引用派生的指针写 field1 时，Miri 报告 write access .. is forbidden 并中止进程；
// main panic 时 catch_unwind 捕获后该次不计入。两种情况该测试都失败。
// 该观察不依赖运行结果：tree-borrows 配置下入口应连续完成 8 次。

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
