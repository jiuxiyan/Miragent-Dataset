// 新增独立检查（structural 范围）。核心操作与出错的访问都写在 main 里，取到的指针与
// 读出的数值只出现在 main 自己的断言中，外部只能观察修复后的入口能否重复完成。
// 若入口在 drop 之后仍访问经 Weak::as_ptr 取得的悬垂指针，Miri 报告
// pointer not dereferenceable；若断言不成立则 panic；若有分配未释放，Miri 报告 memory leaked。
// 这些都会使该测试失败。
// 程序没有 static 状态：每次调用 main 都重新创建并释放自己的 Rc，重复调用之间无需复位。
// 该观察不依赖检查是否开启：official-weakened 与 default-strict 两个配置下预期相同。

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
