// 新增独立检查（structural 范围）。核心操作 unchecked_div(i16::MIN, _) 在 main 的 unsafe 块里完成，
// 商绑定到局部变量后被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍以 i16::MIN 除以 -1 调用 unchecked_div，或改用别的会在该操作数上 panic 的除法写法，
// Miri 分别报告 overflow in signed division 或入口 panic，该次调用不计入，该测试都会失败。
// 该观察不依赖输入与配置：default-strict 与官方目标配置相同。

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
