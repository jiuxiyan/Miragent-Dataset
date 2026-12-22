// 新增独立检查（structural 范围）。核心操作（构造并以模式 `(&_y, _)` 对 x 做 match 的闭包）全部在 main 里，
// 结果被丢弃，外部只能观察修复后的入口能否重复完成。
// 若闭包构造时被捕获的引用仍悬垂，Miri 报告 constructing invalid value: encountered a dangling reference 并中止；
// 若 main 中途 panic，catch_unwind 返回 Err。这些都会使观察值小于 8。
// 该观察与检查是否开启无关：default-strict 与官方配置相同。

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
