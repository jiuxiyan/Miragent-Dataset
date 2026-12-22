// 新增独立检查（structural 范围）。程序没有 main 之外的接口，取地址的结果只在 main 内部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若访问 `**outer` 时 inner 里仍是没有来源（provenance）的悬垂值，物化出的 Box 是悬垂的 Box，
// Miri 报告 constructing invalid value；若入口 panic、断言失败或分配未被释放，该测试同样失败。
// 该观察与是否开启 Stacked Borrows 无关：official-no-stacked 与 default-strict 下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
