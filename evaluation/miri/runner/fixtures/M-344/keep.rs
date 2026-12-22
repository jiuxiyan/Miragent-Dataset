// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 原版的 main 每次执行都在经 ref3 的读取处触发 UB，没有可在原版上做正对照的合法输入，
// 所以只在参考端观察：修复后的入口应能连续完成 8 次。

#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
