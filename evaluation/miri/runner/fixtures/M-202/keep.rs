// 新增独立检查（structural 范围：程序没有 main 之外的接口，转换结果只在 main 的局部作用域内使用，
// 外部只能观察修复后的入口能否重复完成）。
// 若某个 lane 是 NaN、是无穷或截断后超出 i32 范围，to_int_unchecked 底层的 simd_cast 触发 Miri 的
// Undefined Behavior 诊断，测试进程被该诊断中止；若 main 断言失败而 panic，该次调用不算完成。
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
