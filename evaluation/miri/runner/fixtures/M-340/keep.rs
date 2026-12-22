// 新增独立检查（structural 范围）。程序没有 main 之外的接口，x 是 main 的局部变量，
// 两次经指针写入的结果在 main 返回后不可观察，只能观察修复后的入口能否重复完成；
// 若入口仍经没有可充当的已暴露可写节点的通配引用写入，Tree Borrows 会报告 UB；
// 若入口泄漏内存，Miri 会在进程结束时报告。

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
