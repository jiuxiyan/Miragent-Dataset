// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，投影读出的字节被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若访问时存储已被释放（Box 在投影之前被 drop），Miri 报告悬垂指针访问的 Undefined Behavior；
// 若靠不释放 Box 来保住指针，Miri 在进程结束时报告 memory leaked。两种情况该测试都失败。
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
