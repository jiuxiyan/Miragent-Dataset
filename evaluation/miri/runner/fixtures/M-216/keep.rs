// 新增独立检查（structural 范围）。两个数组都是 invalid_array 的局部变量，没有返回值或输出，
// 交换结果无法从外部观察；外部只能观察修复后的入口能否重复完成。
// 若交换仍按 [bool; 100] 读写含 0x02 的存储，Miri 报告 constructing invalid value，
// 该测试失败。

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
