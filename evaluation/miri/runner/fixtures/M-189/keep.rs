// 新增独立检查（structural 范围）。核心操作（对同一数组内相距 4 字节的两个指针求距离）全部在 main 里完成，
// 结果原本被丢弃，外部只能观察修复后的入口能否重复完成。
// 若两指针之间的范围仍越出数组，Miri 在 offset_from 处报告 Undefined Behavior，该测试失败。
// 该观察不依赖配置：default-strict 下预期相同。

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
