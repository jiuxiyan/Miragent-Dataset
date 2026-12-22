// 新增独立检查（structural 范围）。核心操作（构造 Uninit<bool> 并在 match 的被匹配表达式里读出 value 字段）
// 全部写在 main 里，联合体 Uninit 也定义在 main 内部，程序没有 main 之外的接口；外部只能观察修复后的入口能否重复完成。
// 若入口仍从字节为 3 的联合体里读出 bool，Miri 报告 constructing invalid value 并中止进程，该测试失败；
// 若入口 panic 或不返回，同样记录不到 8 次完成。该观察不依赖任何运行结果。

// 观察 1：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        completed += usize::from(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok());
    }
    __miragent_observe("obs1", completed, 8, 7);
}
