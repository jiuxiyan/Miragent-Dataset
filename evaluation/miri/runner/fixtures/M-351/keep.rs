// 新增独立检查（structural 范围）。原题的写入经 wildcard 裸指针 wild、读取经引用 ref3，都发生在 main 的局部变量 x 上，
// 读到的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若 main 仍在经 wild 写入使 ref3 失去权限之后继续经它读取，Miri 报告 Tree Borrows 的 Undefined Behavior，
// 该次调用不会正常完成，本测试失败。
// 该观察在 tree-permissive 与 strict-address-preserving 两个配置下运行，两者都是 Tree Borrows，预期相同。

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
