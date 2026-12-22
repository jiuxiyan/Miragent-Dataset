// 新增独立检查（structural 范围：程序没有 main 之外的接口，写入与读取的结果都被丢弃，
// 外部只能观察修复后的入口能否重复完成）。
// 若写入落在 reb1 的子树之外（兄弟节点的后代或另一棵借用树），Tree Borrows 在最后一次读取处
// 报告 read access … is forbidden，该测试失败。
// 该观察不依赖配置：tree-permissive 与 strict-address-preserving 下预期相同。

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
