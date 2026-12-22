// 新增独立检查（structural 范围）。程序没有 main 之外的接口，读到的值只在 main 内部使用，
// 外部只能观察修复后的入口能否重复完成。
// 若仍对 null（或其他无效）指针解引用，Miri 报告 memory access failed，main 被 Miri 的诊断中止；
// 若入口保留了原题末尾的无条件哨兵 panic! 而不正常返回，该测试同样失败。
// 官方配置不带任何 Miri 参数，与旧语义配置 default-strict 相同，预期与配置无关。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
