// 新增独立检查（structural 范围）。核心操作（把 &u8 引用经 transmute 重解释为 &bool，再读出它指向的值）
// 全部写在 main 里，读出的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍把指向 0x03 的引用重解释为 &bool，Miri 在构造该值时报告 constructing invalid value
// （官方配置带 -Zmiri-recursive-validation，在构造处校验），该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。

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
