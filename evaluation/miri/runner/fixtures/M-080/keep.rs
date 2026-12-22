// 新增独立检查（structural 范围）。核心操作全部在 main 内部的两个线程闭包里完成，
// 写入的内存在 main 返回前即被释放，写入的值不可访问，外部只能观察修复后的入口
// 能否重复完成。若入口泄漏内存（没有释放线程 1 分配的内存）、写入没有与分配排序
// （数据竞争）或在指针发布前写入（解引用 null），Miri 都会报告，该测试都会失败。
// 该观察不依赖调度：official-deterministic 与 default-strict 两个配置下预期相同。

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
