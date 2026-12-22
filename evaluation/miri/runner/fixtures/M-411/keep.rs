// 新增独立检查（structural 范围）。核心操作（由 u32 值经 transmute 重解释出 char、再与 'x' 比较）
// 全部在 main 里完成，比较结果被 `let _x` 丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍把 0xFFFFFF 重解释成 char 并使用它，Miri 在 official-weakened 下于使用处报告
// interpreting an invalid 32-bit value as a char，在 default-strict 下于 transmute 处报告
// constructing an invalid value，该测试失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：official-weakened 与 default-strict 两个配置下预期相同。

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
