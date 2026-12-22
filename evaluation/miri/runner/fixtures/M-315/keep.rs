// 新增独立检查（M-315，structural 范围，dual_end=false）。原版 f 在任何输入上都经尾调用把指向
// 自己栈帧的指针交给 g，没有定义路径，所以这两项只在参考端与候选端运行。
// 观察 1 照 structural 的写法看入口完成性；观察 2 经 f 的尾调用路径看调用方可观察的状态是否保持。

// 观察 1：入口连续调用 8 次都正常完成。
// 若 f 仍把指向自己栈帧的指针经 become 交给 g，g 的读取解引用已释放的栈帧，Miri 报告 dangling；
// 若 main 的输入不在 g 的合法输入域内（如 null），Miri 报告空指针解引用。这些都会使该测试失败。
#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}

// 观察 2：以指向存活 i32 的位置调用 f，尾调用返回后所指内存保持不变。
// g 只读取指针、不修改所指内存。位置放在 Cell 里：Stacked Borrows 对经 *const 转交的冻结位置
// 只授予只读权限（指向普通 i32 时，写入会先被判为 UB），所指内存位于 UnsafeCell 内时写入
// 才是合法操作，“经指针写入”这类偏差才会落到这条断言上而不是 UB 诊断。
#[test]
fn keep_tail_call_preserves_pointee() {
    let slot = std::cell::Cell::new(7_i32);
    f(slot.as_ptr());
    __miragent_observe("obs2", slot.get(), 7, 0);
}
