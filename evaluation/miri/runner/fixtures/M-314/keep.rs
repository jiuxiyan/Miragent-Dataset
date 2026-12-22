// 新增独立检查（M-314，structural 范围，dual_end=false）。核心操作（main 调用按 extern "C" 约定声明的 f，
// 原题经改写成 fn() 的指针以 become 尾调用完成）写在 main 里，main 与 f 都返回 ()，外部只能观察修复后的
// 入口能否重复完成。若 main 仍经类型声明的调用约定与 f 的声明不一致的指针调用 f，Miri 在调用处报告
// Undefined Behavior 并中止；若 main panic，catch_unwind 返回 Err。原版 main 没有合法路径，
// 所以该观察只在参考端与候选端运行。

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
