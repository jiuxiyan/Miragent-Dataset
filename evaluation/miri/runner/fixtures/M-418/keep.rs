// 新增独立检查（structural 范围）。核心操作（经 MaybeUninit<i32> 的存储按值读出一个 i32，再用它做加法）
// 全部在 main 里完成，加法结果被 `let _x` 丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍从未初始化的存储读出 i32，Miri 在读取处报告 reading memory ... uninitialized：
// 这条检查不受 -Zmiri-disable-validation 影响，official-checks-disabled 与 default-strict 下都会拒绝，
// 该测试都会失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：两个配置下预期相同。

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
