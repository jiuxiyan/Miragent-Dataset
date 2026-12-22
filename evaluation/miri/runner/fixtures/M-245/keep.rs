// 新增独立检查（structural 范围）。程序没有 main 之外的接口，被写的位置与断言的值都只在 main 内部，
// 外部只能观察修复后的入口能否重复完成。
// 若写入仍落在提升为常量的只读分配上，Miri 报告 writing to alloc<N> which is read-only；若仍由共享引用
// 派生可变引用写入，开启 Stacked Borrows 时同样被拒；若末尾的断言失败，main panic，该次调用不计入。
// 该观察与是否开启有效性检查、Stacked Borrows 无关：official-weakened 与 default-strict 下预期相同。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
