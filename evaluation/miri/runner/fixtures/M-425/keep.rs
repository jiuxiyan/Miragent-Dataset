// 新增独立检查（structural 范围）。核心操作（由指向 42 的可变引用经 transmute 重解释出目标类型的值，再 forget）
// 全部在 main 里完成，x 被 forget 丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍构造出指向 `!` 的 Box，或 Box 指向的 i32 在 Box 仍存在时已经结束生命期，Miri 在构造该值时报告
// constructing invalid value（encountered a box pointing to uninhabited type / encountered a dangling box），该测试失败；
// 若入口让指向栈上变量的 Box 被释放、留下未释放的堆分配，或 panic，同样记录不到 8 次完成。
// 该观察不依赖配置：default-strict 与官方参数相同。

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
