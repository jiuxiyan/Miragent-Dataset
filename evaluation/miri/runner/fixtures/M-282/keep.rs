// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 原版经共享引用读取之后再经可变引用读取，Miri 在该读取处报告 UB 并中止进程；
// 修复后的入口每次调用都应正常返回。该观察不依赖调度或输入。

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
