// 新增独立检查（structural 范围）。核心操作是 main 里的一次 0 元素复制，data 是局部变量，
// 外部只能观察修复后的入口能否重复完成。
// 若候选仍以未对齐的指针做复制（intrinsic 或其标准库包装），Miri 报告对齐错误
// （或包装函数的断言 panic）；若把复制换成会访问无效内存的操作，Miri 同样拒绝。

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
