// 新增独立检查（structural 范围）。核心操作（由数据指针与 vtable 指针拼出宽指针，再经它建立
// `FunnyPointer` 的 trait 对象引用）写在 `FunnyPointer::from_data_ptr` 里，结果 `_raw` 在 main 里
// 被丢弃，外部只能观察修复后的入口能否重复完成。原版的 `from_data_ptr` 在保持项可构造的任何输入上
// 都构造无效的宽指针（见契约 dual_end_note），所以保持项只在参考端运行。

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
