// 新增独立检查（structural 范围）。核心操作（构造联合体、以 x 为位置读出字段并作为 match 的被匹配值绑定）
// 全部在 main 里完成，读出的值没有被使用，Void 与 Uninit 是 main 内部的局部类型，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍读出并绑定类型为 Void 的值，Miri 报告 constructing invalid value，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察只在一个配置（default-strict）下运行，预期如登记。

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
