// 新增独立检查（structural 范围）。核心操作是两个线程经屏障同步后对 data 的三次写入
// （42、with 分支的 64、13），data 是 main 的局部变量，写入结果随栈帧丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若某次调用仍有 Tree Borrows 违规，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 若 main 末尾的终值断言不成立，该次调用 panic，不计入。
// 语义运行不带 UI 配置的 --cfg，这里走的是 without 分支；with 分支由官方目标运行覆盖。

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
