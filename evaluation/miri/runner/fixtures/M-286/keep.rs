// 新增独立检查（structural 范围：程序没有 main 之外的接口，写入的值与读出的结果都只在
// main 的局部作用域内，外部只能观察入口完成性）。
// 若入口仍经重借用之前派生、已被弹出的指针或引用访问，Miri 报告 Stacked Borrows 的
// Undefined Behavior，该测试失败。
// 该观察不依赖任何运行结果：修复后的入口每次调用都应正常返回。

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
