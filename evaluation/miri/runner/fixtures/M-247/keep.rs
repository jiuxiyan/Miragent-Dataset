// 新增独立检查（M-247，structural 范围）。核心操作是 main 内经由 `*const !` 指针读取所指对象的值，
// 读取结果只在 main 内部使用，f 的形参类型是 `!`、不会被进入，外部只能观察修复后的入口能否重复完成。
// 若 main 仍按 `!` 读取并把该值交给 f，Miri 在关闭有效性检查的配置下报告 entering unreachable code，
// 在开启有效性检查的配置下在读到无效值处报告；若断言失败，catch_unwind 返回 Err。这些都会使该测试失败。
// 该观察不依赖配置：official-no-validation 与 default-strict 两个配置下预期相同。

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
