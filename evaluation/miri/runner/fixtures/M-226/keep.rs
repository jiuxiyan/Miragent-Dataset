// 新增独立检查（structural 范围：程序没有 main 之外的接口，右移的结果只在 main 的局部作用域内存在，
// 外部只能观察修复后的入口能否重复完成）。
// 若移位量不小于 i64::BITS（64），Miri 报告 Undefined Behavior，测试进程被该诊断中止；
// 若 main panic（例如 >> 的移位量越界触发溢出检查，或带检查的右移在无结果分支上 unwrap），
// 该次调用不算完成。这些都会使该测试失败。
// 该观察不依赖配置：default-strict 与官方参数相同（均为空），预期相同。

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
