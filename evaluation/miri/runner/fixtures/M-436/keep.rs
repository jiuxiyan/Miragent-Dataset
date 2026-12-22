// 新增独立检查（structural 范围：程序没有 main 之外的接口，只能观察入口完成性）。
// 核心操作（产生一个指向 i32 的 *const dyn fmt::Debug 值）全部在 main 里完成，值被丢弃。
// 若入口仍由 &dyn Send 重解释出该值，Miri 在 transmute 处报告
// constructing invalid value: wrong trait in wide pointer vtable，测试进程被中止；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察只在一个配置（default-strict，与官方配置相同）下运行。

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
