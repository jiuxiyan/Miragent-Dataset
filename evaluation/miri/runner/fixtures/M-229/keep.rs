// 新增独立检查（structural 范围）。核心操作（取得一个 `!` 类型的值槽并丢弃）全部在 main 里完成，
// 取得的值被 `let _ =` 丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍读出 `!` 的值（std::mem::uninitialized、std::mem::zeroed、对 MaybeUninit<!> 调用 assume_init），
// Miri 报告 constructing invalid value: encountered a value of the never type `!`，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：唯一的旧语义配置 default-strict 与官方配置相同。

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
