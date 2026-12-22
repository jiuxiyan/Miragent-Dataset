// 新增独立检查（structural 范围）。核心操作（在 custom MIR 的 main 里对局部变量 val 赋值并经 Return() 返回）
// 全部在 main 的 custom MIR 函数体里完成，赋给 val 的值从未被读取，外部只能观察修复后的入口能否重复完成。
// 若赋值仍在 StorageLive 之前执行（写的是存储尚未置为存活的局部变量），Miri 报告
// accessing a dead local variable 并中止运行，该测试失败。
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
