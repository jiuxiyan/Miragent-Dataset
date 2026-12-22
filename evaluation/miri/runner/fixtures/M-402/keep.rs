// 新增独立检查（structural 范围）。核心操作（把偏移一个元素的 *const i32 转成 &i32）全部写在 main 里，
// 结果 _x 从未使用，外部只能观察修复后的入口能否重复完成。
// 若入口仍由悬垂指针建立引用，Miri 在构造该值时报告 constructing invalid value，
// 该测试失败。该观察不依赖任何运行结果。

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
