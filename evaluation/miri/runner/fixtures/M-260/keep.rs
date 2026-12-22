// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，读到的值在 main
// 内被丢弃，外部只能观察修复后的入口能否重复完成。
// 若复制仍按与原指针错位的指针类型进行、读回的指针没有来源，Miri 在解引用处报告
// memory access failed（dangling pointer, no provenance），该测试失败。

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
