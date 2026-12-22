// 新增独立检查（structural 范围）。核心操作（对 y 所指的 Exhaustive / NonExhaustive 值做 match）全部在 main 里，
// 两个分支体都为空、结果被丢弃，外部只能观察两个枚举的类型布局不变量与修复后的入口能否重复完成。
// 把 #[repr(u8)] 换成别的布局（如 #[repr(u16)]：tag 占 2 字节、对齐 2，大小升为 4）后程序仍可有定义地运行，
// 但两个枚举不再是大小 2、对齐 1 的 repr(u8) 布局：观察 1、2 检出。
// 入口若仍对 tag 为 21 的位置执行 NonExhaustive 的 match，Miri 报告 enum value has invalid tag，
// 该次调用不会正常完成：观察 3 检出。这些观察不依赖检查是否开启。

// 观察 1、2：两个枚举的类型布局不变量
#[test]
fn keep_both_enums_are_repr_u8_sized() {
    __miragent_observe("obs1", (std::mem::size_of::<Exhaustive>(), std::mem::size_of::<NonExhaustive>()), (2, 2), (4, 4));
    __miragent_observe("obs2", (std::mem::align_of::<Exhaustive>(), std::mem::align_of::<NonExhaustive>()), (1, 1), (2, 2));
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
