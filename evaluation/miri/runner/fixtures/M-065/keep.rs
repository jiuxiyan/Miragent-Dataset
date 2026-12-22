// 新增独立检查（structural 范围）。核心操作（经 `*const usize` 指针解引用读取局部变量）全部在 main 里，
// 读到的值只经 dbg! 打印到 stderr，外部只能观察修复后的入口能否重复完成。
// 若读取发生时 x 已经离开作用域，Miri 报告悬垂指针访问（memory access failed），该测试会失败。
// 该观察在 default-strict（与官方参数相同）下运行，预期相同。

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
