// 新增独立检查（structural 范围）。程序没有 main 之外的接口，写入的值与释放的结果都被丢弃，
// 只能观察修复后的入口能否重复完成；若入口仍经 wildcard 释放，Miri 会立即报告
// deallocation through <wildcard> ... is forbidden，若入口重复释放或泄漏内存，Miri 同样会报告。
// 该观察不依赖来源检查的模式：tree-permissive 与 strict-address-preserving 两个配置下预期相同。

// 观察 1：入口连续调用 8 次都正常返回
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}
