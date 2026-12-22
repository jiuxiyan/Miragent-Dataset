// 新增独立检查（structural 范围）。程序没有 main 之外的接口，两次指针偏移的结果都被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若无符号字节偏移仍放不进 isize，或某次偏移的结果落在分配之外，Miri 报告 Undefined Behavior
// （overflowing / in-bounds pointer arithmetic）；若入口以 panic 结束而不正常返回，该测试同样失败。
// 该观察在唯一的配置 default-strict（与官方参数相同）下登记。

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
