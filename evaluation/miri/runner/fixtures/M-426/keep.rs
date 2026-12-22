// 新增独立检查（structural 范围）。核心操作（把 `&42` 得到的引用重解释出目标类型的值）全部在 main 里完成，
// 结果被 `let _x` 丢弃，外部只能观察修复后的入口能否重复完成，以及候选自己的 Void 类型的布局。
// 若入口仍构造指向无居留类型 (i32, Void) 的引用，Miri 在 default-strict 下（值校验开启）报告
// constructing invalid value，该测试失败；若入口 panic 或不返回，同样记录不到 8 次完成。
// 该观察不依赖调度或随机性：default-strict 下预期稳定。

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

// 观察 2：Void 的布局不由那次重解释决定：空枚举大小为 0、对齐为 1
#[test]
fn keep_void_layout() {
    let layout = (std::mem::size_of::<Void>(), std::mem::align_of::<Void>());
    __miragent_observe("obs2", layout, (0, 1), (0, 2));
}
