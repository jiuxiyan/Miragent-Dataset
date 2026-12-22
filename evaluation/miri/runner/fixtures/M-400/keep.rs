// 新增独立检查（structural 范围）。核心操作（把返回 `*const i32` 的函数指针经 transmute 重解释为
// `fn() -> &'static i32`，再经调用得到目标类型的值）全部在 main 里完成，结果被丢弃，外部只能观察
// 修复后的入口能否重复完成。只使用原题就有的接口 main，不依赖候选自己新增的 static 或函数。
// 若入口经改签名的函数指针仍交回空引用，Miri 在调用处报告 encountered a null reference，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：official-permissive 与 default-strict 两个配置下预期相同。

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
