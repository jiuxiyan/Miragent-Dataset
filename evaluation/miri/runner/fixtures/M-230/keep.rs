// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 修复后的 main 经裸指针对局部变量 y 做一次写入，y 随 main 返回而销毁，
// 写入的值无法从外部观察；外部只能观察入口能否无 UB 地重复完成。
// 若元素个数对应的总字节数仍溢出，或写入越出 y 的存储，
// Miri 报告 Undefined Behavior，该测试失败。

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
