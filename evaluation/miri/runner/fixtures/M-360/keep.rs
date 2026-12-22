// 新增独立检查（structural 范围）。程序没有 main 之外的接口，x 是 main 的局部变量，
// 经指针写入的结果在 main 返回后不可观察，只能观察修复后的入口能否重复完成；
// 若最后一次写入仍经找不到允许写入的已暴露节点的通配指针、或经已被读取冻结的引用完成，
// Miri 报告 Undefined Behavior，该测试失败。

// 观察 1：入口连续调用 8 次都不 panic
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
