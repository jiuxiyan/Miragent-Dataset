// 新增独立检查（structural 范围）。核心操作（main 里对 r 所指的 E 做 match）全部在 main 里，
// 两个分支体都为空、结果被丢弃，外部只能观察 E 的类型布局不变量与修复后的入口能否重复完成。
// 去掉 E 的 #[repr(C)] 会让程序不再触发 UB，但 E 不再是大小 4、对齐 4 的 C 枚举布局：观察 1、2 检出。
// 入口若仍对判别值 1 的位置做 match，Miri 报告 read discriminant of an uninhabited enum variant，
// 该次调用不会正常完成：观察 3 检出。该观察不依赖检查是否开启。

// 观察 1、2：E 的类型布局不变量
#[test]
fn keep_e_layout_is_c_int_sized() {
    __miragent_observe("obs1", std::mem::size_of::<E>(), 4, 1);
    __miragent_observe("obs2", std::mem::align_of::<E>(), 4, 1);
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
