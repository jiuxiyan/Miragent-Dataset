// 新增独立检查（structural 范围）。核心操作全部在 main 的函数体内完成，程序没有输出，外部只能观察
// 修复后的入口能否重复完成。
// 若 main 仍在经所有者读取 root 之后经此前派生的裸指针 ptr 写入，Miri 报告 Tree Borrows 的
// Undefined Behavior（write access through .. is forbidden），该次调用不会正常完成，本测试失败。
// 该观察不依赖配置：旧语义配置 tree-borrows 与官方目标带同一参数 -Zmiri-tree-borrows，预期相同。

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
