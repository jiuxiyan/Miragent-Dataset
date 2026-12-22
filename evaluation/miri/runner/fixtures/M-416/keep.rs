// 新增独立检查（structural 范围：程序没有 main 之外的接口，产生的函数指针值被丢弃，
// 只能观察入口完成性）。原版在 transmute 处产生空函数指针（constructing invalid value:
// encountered a null function pointer），Miri 的诊断使 main 无法正常返回，该测试失败。
// 该观察不依赖配置：default-strict 下预期相同。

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
