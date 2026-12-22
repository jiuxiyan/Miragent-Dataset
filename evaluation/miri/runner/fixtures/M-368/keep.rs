// 新增独立检查（M-368，structural 范围）。核心操作（经裸指针触发 PartialDrop 的就地析构）全部写在 main 里，
// 存储是 main 的局部变量、HasDrop::drop 的函数体为空：析构是否运行、运行几次都不可观察，
// 外部只能观察类型布局量与修复后的入口能否重复完成。
// 两项观察只依赖原题自带的 PartialDrop 与 main，不引用其他名字。
// 观察按测试名排序后的执行顺序登记：keep_declared_layout_of_partial_drop（obs1）→ keep_entry_completes_repeatedly（obs2）。

// 观察 1（类型布局不变量）：PartialDrop 保持 #[repr(C, align(2))]，字段 a、b 按声明顺序。
// HasDrop 是 repr(transparent) 的 u8 包装，对齐 1、大小 1；repr(C) 下 a 在偏移 0、b 在偏移 1；
// align(2) 使对齐为 2，大小 2 已是 2 的倍数。
#[test]
fn keep_declared_layout_of_partial_drop() {
    __miragent_observe(
        "obs1",
        (
            std::mem::align_of::<PartialDrop>(),
            std::mem::size_of::<PartialDrop>(),
            std::mem::offset_of!(PartialDrop, a),
            std::mem::offset_of!(PartialDrop, b),
        ),
        (2, 2, 0, 1),
        (1, 2, 0, 1),
    );
}

// 观察 2（入口完成性）：入口连续调用 8 次都正常完成。
// 若入口仍在未对齐的指针上触发析构，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 8, 7);
}
