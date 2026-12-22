// 新增独立检查（structural 范围）。核心操作（经裸指针把 x 的一个元素复制到 y）全部在 main 里完成，
// 复制结果只保存在 main 的局部变量里，外部只能观察修复后的入口能否重复完成。
// 若元素个数仍使总字节数溢出、或超出两个局部变量的有效范围，Miri 会报告 UB，该测试失败。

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
