// 新增独立检查（structural 范围）。程序没有 main 之外的接口，x 与读到的值都是 main 的局部变量，
// 写入和读取的结果在 main 返回后不可观察，只能观察修复后的入口能否重复完成；
// 若入口仍经已被那次写入禁用的 ref2 读取，Miri 会报告 Undefined Behavior，该测试失败。
// 该观察不依赖 provenance 模式：tree-permissive 与 strict-address-preserving 两个配置下预期相同。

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
