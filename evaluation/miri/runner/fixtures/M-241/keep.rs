// 新增独立检查（structural 范围）。核心操作（经裸指针对按单变体枚举解释的存储做两次 match）全部在 main 的
// unsafe 块里，分支体为空、结果被丢弃，外部只能观察两个枚举的类型布局不变量与修复后的入口能否重复完成。
// 去掉 #[repr(u8)] 会让单变体枚举不再单独存放判别值（大小不再是 2）：观察 1、2 检出。
// 入口若仍在判别值字节未初始化（或不是合法判别值）时执行第二次匹配，Miri 报告 UB，该次调用不会正常完成：
// 观察 3 检出。该观察不依赖检查是否开启。

// 观察 1、2：两个枚举的类型布局不变量
#[test]
fn keep_discriminant_layout() {
    __miragent_observe("obs1", std::mem::size_of::<Exhaustive>(), 2, 1);
    __miragent_observe("obs2", std::mem::size_of::<NonExhaustive>(), 2, 1);
}

// 观察 3：入口连续调用 8 次都正常完成
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 8, 7);
}
