// 新增独立检查（structural 范围）。核心操作（经裸指针解引用建立引用再转回裸指针）全部在 main 里，
// 得到的裸指针被丢弃，外部只能观察修复后的入口能否重复完成。
// 若访问时指针仍然悬垂（不带来源、不指向任何存活的存储），Miri 报告 pointer not dereferenceable；
// 若指针指向已经结束生命周期的存储，Miri 报告对已失效存储的访问。这些都会使该测试失败。
// 该观察不依赖检查是否开启：official-weakened 与 default-strict 两个配置下预期相同。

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
