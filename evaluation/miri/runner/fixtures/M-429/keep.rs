// 新增独立检查（M-429，structural 范围）。核心操作（evil 经指针写入 Bool 的标签、产生目标类型的那个值）
// 发生在 evil 里、由 main 调用；原版写入的标签 44 使随后读出的值无效，evil 的效果无法在原版与参考之间
// 双端对照。这里只观察修复后的入口能否重复完成，以及候选自己的 Bool 类型的布局。
// 若 evil 仍写入非法标签，Miri 在 main 的 `let y = x;` 处报告 constructing invalid value，入口完成性测试
// 记录不到 8 次完成；若入口 panic 或不返回，同样记录不到。
// 唯一的配置 default-strict 与官方配置相同。
// 观察顺序按测试名排序后的执行顺序登记：obs1（keep_entry_completes_repeatedly）、obs2（keep_enum_layout）。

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

// 观察 2：Bool 是 repr(u32) 的无字段枚举，大小与对齐都等于 u32 的 4 个字节
#[test]
fn keep_enum_layout() {
    let layout = (std::mem::size_of::<Bool>(), std::mem::align_of::<Bool>());
    __miragent_observe("obs2", layout, (4, 4), (1, 1));
}
