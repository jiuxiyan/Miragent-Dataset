// 新增独立检查（structural 范围）。核心操作（把 MyBox<i32> 值经 transmute 重解释成 Box<i32, MyAlloc>）
// 全部写在 main 里，结果 _b 被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍把分配器字段未初始化的值转成 Box<i32, MyAlloc>，Miri 在 transmute 处报告 constructing invalid value，
// 该测试失败；若入口因 _b 的析构而 panic，同样记录不到 8 次完成。
// 该观察不依赖配置：official-no-stacked 与 default-strict 两个配置下预期相同。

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
