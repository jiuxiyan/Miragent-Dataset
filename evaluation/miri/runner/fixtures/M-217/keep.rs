// 新增独立检查（structural 范围）。核心操作写在 invalid_scalar 的两个局部变量上，
// 函数返回 ()，交换结果随栈帧丢弃，外部只能观察修复后的入口能否重复完成。
// 若交换时某个位置不是 bool 的有效值，Miri 报告 constructing invalid value 并中止，
// 该测试失败。
// 语义运行不带 UI 配置的 --cfg，这里走的是两个分支都未选中的默认分支；
// 入口完成性在两个 revision 分支修复后都应成立，各分支由官方目标运行覆盖。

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
