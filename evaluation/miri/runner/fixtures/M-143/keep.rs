// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 核心操作是 main 里依次执行的三条 assume 调用：假设没有返回值，x 是 main 的局部变量，
// 外部只能观察修复后的入口能否重复完成。
// 若任一条假设的谓词为 false，Miri 报告 `assume` called with `false`；若 main panic，
// 该测试同样失败。该观察不依赖任何 Miri 选项，default-strict 下预期与官方配置相同。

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
