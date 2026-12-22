// structural 范围：程序没有 main 之外的接口，产生的 [f32; 1] 值在 main 里被丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍读出未初始化的 f32（如 std::mem::uninitialized::<[f32; 1]>() 或
// MaybeUninit::uninit().assume_init()），Miri 报告 constructing invalid value，
// 该测试记录不到 8 次完成。
// 该观察不依赖任何运行结果：default-strict 与官方目标配置相同。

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
