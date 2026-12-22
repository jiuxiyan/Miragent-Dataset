// 新增独立检查（structural 范围）。核心操作（经裸指针读取所指的元组、经它派生指向第二个字段的可变引用并放进单元素组返回）
// 写在 main 之外的 foo 里，foo 读到的值在函数内被丢弃，main 只是调用一次 foo、不使用返回的引用，
// 外部只能观察修复后的入口能否重复完成。原版 foo 在任何输入上都没有定义，所以只在参考端运行。
// 若 foo 仍在经裸指针读取之后返回在此之前派生的引用，Miri 报告 Stacked Borrows 的
// Undefined Behavior，该次调用不会正常完成，本测试失败。
// 该观察不依赖配置：stacked-borrows 与官方目标是同一解释器配置，tree-borrows 下预期相同。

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
