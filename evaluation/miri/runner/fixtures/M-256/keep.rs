// 新增独立检查（structural 范围）。核心操作全部在 main 内部完成，读到的值只在 main 里
// 与 0 比较，外部只能观察修复后的入口能否重复完成。
// 若恢复出来的指针仍没有来源（指针字节被错位拼接），Miri 在解引用处报告 no provenance
// 并中止；若读到的值不是 0，断言 panic。这两种情况都会让该测试失败。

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
