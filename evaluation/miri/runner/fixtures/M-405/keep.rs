// 新增独立检查（structural 范围）。核心操作（在 unsafe 块里经 std::mem::transmute 由一个 u8 字节重解释出 bool 值）
// 全部在 main 里完成，结果被 `let _b` 丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍把无效编码（如字节 2）重解释为 bool，Miri 在构造该值时报告 constructing invalid value 并中止，
// 该测试失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖任何运行结果。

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
