// 新增独立检查（structural 范围）。程序没有 main 之外的接口：write_second 是 main 内的嵌套函数，
// 写入的位置是 main 内的临时变量且初值即 0，外部只能观察修复后的入口能否重复完成：
// main 若仍经与受保护的 x 并列（或位于其上）的指针写入，Miri 在 write_second 内就报告 UB
// （catch_unwind 拦不住解释器的诊断）；若入口 panic，catch_unwind 返回 Err。

// 观察 1：入口连续调用 8 次都不 panic、不触发 Miri 诊断
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
