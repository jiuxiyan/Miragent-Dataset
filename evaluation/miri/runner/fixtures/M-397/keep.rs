// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 修复后的 main 经 transmute 得到 g，并以指向存活 i32 的裸指针调用它：f 收到的引用非空、
// 对齐、指向有效的值，函数体为空，没有会 panic 的操作，所以每次调用都应正常返回。
// 若入口仍把空指针传给 g，Miri 报告 constructing invalid value: encountered a null reference，
// 该次调用不会正常完成；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖来源模式：official-permissive 与 default-strict 两个配置下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
