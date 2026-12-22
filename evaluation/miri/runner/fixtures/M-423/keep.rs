// 新增独立检查（structural 范围）。核心操作（由一个引用经 transmute 重解释出 Box<bool>，再读出它指向的值）
// 全部写在 main 里，读出的值被丢弃，外部只能观察修复后的入口能否重复完成。
// 若入口仍让 Box<bool> 指向 0x03，Miri 在构造该值时报告 constructing invalid value
// （官方配置带 -Zmiri-recursive-validation，在构造处校验所指对象），该测试失败；
// 若 Box 由共享引用伪造（解引用处的 Unique 重标签被 Stacked Borrows 拒绝）、被 drop
// （堆释放操作释放栈地址），或入口 panic / 不返回，同样记录不到 8 次完成。
// 该观察不依赖任何运行结果。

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
