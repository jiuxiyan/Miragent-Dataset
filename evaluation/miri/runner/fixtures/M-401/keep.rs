// 新增独立检查（structural 范围，M-401）。核心操作（经 transmute 重解释出一个 `&i32` 类型的值）全部写在 main 里，
// 产生的引用是 main 的局部变量，原题里从未使用，外部只能观察修复后的入口能否重复完成。
// 若入口仍构造出不指向存活存储的引用，Miri 的有效性检查在构造该值时报告 constructing invalid value，
// 该测试失败；若入口 panic，catch_unwind 捕获后该次不计入。
// 有效性检查在 official-no-stacked 与 default-strict 下都开启：该观察不依赖 Stacked Borrows 是否开启，
// 两个配置下预期相同。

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
