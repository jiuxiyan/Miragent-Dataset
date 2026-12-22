// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 原题经 *const i8 读取零大小局部变量地址处的 1 字节，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 修复后的入口每次调用都应正常返回。入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
// 该观察只依赖每个程序都有的 main，不引用任何其他名字；预期不依赖配置。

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
