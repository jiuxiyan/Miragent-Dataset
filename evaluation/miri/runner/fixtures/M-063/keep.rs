// 新增独立检查（structural 范围）。核心操作全部在 main 里完成，投影的结果被 match 的通配符分支丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若投影 (*p).1 发生在 Box 释放之后，Miri 报告 Undefined Behavior（in-bounds pointer arithmetic failed）；
// 若 Box 没有被释放，Miri 在进程结束时报告 memory leaked。这两种情况都会使该测试失败。
// 该观察在 official-weakened 与 default-strict 两个配置下预期相同。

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
