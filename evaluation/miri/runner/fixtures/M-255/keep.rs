// 新增独立检查（structural 范围）。核心操作（地址往返与经恢复出来的指针读取）全部在 main 里完成，
// 读出的值只在 main 内部使用，外部只能观察修复后的入口能否重复完成；
// 另外观察 main 之外唯一的类型 E：两个变体是否各自保存它们的 usize 载荷。
// 若入口仍经没有来源的指针读取，Miri 报告 Undefined Behavior（no provenance）并中止进程，
// 该测试都会失败。两项观察都不依赖 Miri 参数。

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

// 观察 2：E 的两个变体各自保存 usize 载荷
#[test]
fn keep_variants_preserve_payloads() {
    let a = E::Var1(usize::MAX - 1);
    let b = E::Var2(7);
    let (x, y) = match (a, b) {
        (E::Var1(x), E::Var2(y)) => (x, y),
        _ => (0, 0),
    };
    __miragent_observe("obs2", (x, y), (usize::MAX - 1, 7), (7, usize::MAX - 1));
}
