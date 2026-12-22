// 新增独立检查（structural 范围）。核心操作（分配、经 realloc 重分配、读取、释放）全部在 main 里完成，
// 读出的字节被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口在 realloc 之后仍经旧指针读取，Miri 报告对已释放分配的访问；
// 若没有释放最终存活的那块分配，Miri 在进程结束时报告 memory leaked。这两种情况该测试都会失败。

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
