// 新增独立检查（structural 范围）。核心操作（在读出之前已初始化的 MaybeUninit<[*const u8; 1]> 存储，
// 经 assume_init() 按值读出一个指针数组）全部在 main 里完成，读出的值被 `let _val` 丢弃，
// 外部只能观察修复后的入口能否重复完成。
// 若入口仍从 MaybeUninit::uninit() 留下的未初始化存储读出指针数组，Miri 在读出处报告
// constructing invalid value（encountered uninitialized memory, but expected a raw pointer），
// 该测试都会失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖配置：default-strict 与官方目标参数相同，预期相同。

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
