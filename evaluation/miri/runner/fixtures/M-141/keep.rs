// 新增独立检查（M-141，structural 范围）。核心操作是 main 内经函数指针 f 的调用：原版丢弃调用结果，
// main 没有输出或返回值，外部只能观察修复后的入口能否重复完成。
// 若 main 仍把指向普通内存的数据指针当函数指针调用，Miri 报告 using .. as function pointer but it
// does not point to a function 并中止；若 main panic（例如参考内断言失败），catch_unwind 返回 Err。
// 该观察不依赖调度与借用模型，official-no-validation 与 default-strict 两个配置下预期相同。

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
