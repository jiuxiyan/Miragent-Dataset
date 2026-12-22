// 新增独立检查（structural 范围）。核心操作（StorageLive 重置局部变量之后读取它）全部在 main 的
// custom MIR 函数体里完成，读出的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若重置之后没有重新初始化就读取 val，Miri 报告 constructing invalid value（未初始化内存）
// 并中止运行，该测试失败。
// 该观察不依赖借用模型：default-strict 下预期相同。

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
