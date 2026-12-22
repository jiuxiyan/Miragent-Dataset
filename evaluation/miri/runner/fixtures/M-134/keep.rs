// 新增独立检查（structural 范围）。核心操作（取 f 的函数指针并经该指针调用）全部在 main 内完成，
// 调用结果在 main 内检查后丢弃，外部只能观察修复后的入口能否重复完成。
// 若指针类型仍与被调函数的签名不一致，Miri 在调用处报告 Undefined Behavior；
// 若调用结果与 f 的定义不符，main 内的断言 panic。两种情况都会使该测试失败。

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
