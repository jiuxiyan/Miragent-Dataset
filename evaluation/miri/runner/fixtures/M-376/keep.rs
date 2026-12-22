// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 读取结果在 main 内被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍经未对齐的指针读取，Miri 报告对齐违例并中止，该测试失败；
// 若读取越出指针的来源范围，开启 Stacked Borrows 的配置下同样被 Miri 中止；
// 入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
// 该观察只依赖每个程序都有的 main，不引用任何其他名字；两个旧语义配置下预期相同。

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
