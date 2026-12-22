// 新增独立检查（structural 范围）。核心操作（把字节缓冲区下标 4 处写成 42）直接写在 main 里，
// 写入的缓冲区是 main 的局部存储，main 返回后不可见。可独立观察的效果只有入口能否重复完成。
// 入口若仍向字面量的只读存储写入，Miri 报告 writing to alloc1 which is read-only；
// 若写入经共享引用转写而来的引用进行，开启 Stacked Borrows 时 Miri 报告别名违规；
// 若候选自己的断言不成立，入口 panic。这些都会使该测试失败。
// 该观察不依赖解释器配置：official-no-stacked 与 default-strict 两个配置下预期相同。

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
