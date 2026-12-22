// 新增独立检查（structural 范围）。核心操作（经 transmute 构造宽指针后解引用取位置并重新借用）全部在 main 里完成，
// 重新借用得到的引用被丢弃，外部只能观察修复后的入口能否重复完成。
// 若重新借用时宽指针的元数据仍越出缓冲区的分配，Miri 报告建立悬垂引用的 Undefined Behavior，该测试失败。
// 该观察不依赖 Stacked Borrows 是否开启：official-no-stacked 与 default-strict 两个配置下预期相同。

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
