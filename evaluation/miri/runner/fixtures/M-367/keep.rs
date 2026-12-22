// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 若入口仍经对齐不足的指针访问，Miri 在 -Zmiri-symbolic-alignment-check 下报告 UB 并中止；
// 若入口断言失败则 panic。两种情况该测试都会失败。
// 该观察不依赖配置：official-symbolic 与 default-strict 下预期相同。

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
