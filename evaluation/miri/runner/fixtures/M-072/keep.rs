// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，两次投影取得的地址被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若某次投影的位置落在指针所指分配之外（例如 v 的存储没有扩大到与转换后的类型一致），
// Miri 报告 in-bounds pointer arithmetic failed 的 Undefined Behavior，该测试失败。
// 该观察不依赖三项 Miri 检查是否开启：official-weakened 与 default-strict 两个配置下预期相同。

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
