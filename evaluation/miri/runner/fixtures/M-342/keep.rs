// 新增独立检查（structural 范围）。程序没有 main 之外的接口，经引用读出的值在 main
// 内部消耗，只能观察修复后的入口能否重复完成：main 若仍经已被写入禁用的引用读取，Miri
// 在第一次调用时就报告 UB（catch_unwind 拦不住解释器的诊断）；若入口 panic，
// catch_unwind 返回 Err；若入口泄漏内存，Miri 会在进程结束时报告。
// 该观察不依赖 provenance 模式：tree-permissive 与 strict-address-preserving 下预期相同。

// 观察 1：入口连续调用 8 次都不 panic、不触发 Miri 诊断
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
