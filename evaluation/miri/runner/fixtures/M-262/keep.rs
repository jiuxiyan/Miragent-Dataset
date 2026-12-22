// 新增独立检查（structural 范围）。核心操作（取地址、由整数恢复指针、经恢复出的指针读取）
// 全部在 main 内部完成，读取结果只用于 main 内的断言，外部只能观察修复后的入口能否重复完成。
// 若恢复出来的指针不带来源（对未暴露的地址调用 with_exposed_provenance），Miri 报告
// dangling pointer (it has no provenance) 并中止；若读到的值不是 3，main 自己的断言失败而 panic。
// 这两种情况该测试都会失败。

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
