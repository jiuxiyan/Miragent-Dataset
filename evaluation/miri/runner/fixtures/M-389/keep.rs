// 新增独立检查（structural 范围）。核心操作（取地址、指针转换、经指针的两步写入与读取）全部在 main 的
// mir! 块里完成，读出的 [u8; 4] 是 main 的局部变量且从未被使用，外部只能观察修复后的入口能否重复完成。
// 若读取时 padding 字节仍未初始化（聚合整体赋值之后直接读取），Miri 在该语句报告
// constructing invalid value ... encountered uninitialized memory 并中止运行，该测试失败。
// 该观察不依赖借用模型：default-strict 与官方目标的参数相同。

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
