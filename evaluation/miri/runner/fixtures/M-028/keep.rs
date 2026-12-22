// 新增独立检查（structural 范围）。核心操作（把 Box<u16> 转成裸指针、再以同一元素类型经
// Box::from_raw 重建所有权并释放）全部写在 main 里，裸指针与重建的 Box 只存在于 main 的局部作用域，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍以不匹配的类型重建 Box（指针必须按 size_of::<T>() 可解引用），或有其他非法访问、
// 重复释放，Miri 报告 Undefined Behavior 并中止进程，该测试失败；若入口泄漏内存（重建的 Box
// 没有被释放），Miri 在进程结束时报告 memory leaked；若入口 panic，该次调用不计入。
// 该观察不依赖借用模型：stack-no-validation 与 tree-no-validation 两个配置下预期相同。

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
