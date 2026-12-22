// 新增独立检查（structural 范围）。核心操作（经裸指针改写宽引用的数据部分，再重借用它）全部在 main 里完成，
// 重借用得到的 _ptr 与缓冲区都是 main 的局部变量，外部只能观察修复后的入口能否重复完成，
// 以及 main 非法路径的来源类型 MuchAlign 的布局量。
// 若入口仍把未对齐的地址写进宽引用再重借用，Miri 报告 Undefined Behavior 并中止，该测试失败；
// 入口 panic 时 catch_unwind 捕获到 panic，completed 小于 8。
// 两项观察只用每个程序都有的 main 与原题自带的 MuchAlign，不引用任何其他名字，也不依赖配置。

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

// 观察 2：类型布局不变量。MuchAlign 保持 #[repr(align(256))]：对齐 256；没有字段的单元结构体大小 0。
// 测试名排在 keep_entry_completes_repeatedly 之后，使 obs2 是最后一个执行的观察。
#[test]
fn keep_much_align_layout() {
    __miragent_observe(
        "obs2",
        (std::mem::align_of::<MuchAlign>(), std::mem::size_of::<MuchAlign>()),
        (256, 0),
        (1, 0),
    );
}
