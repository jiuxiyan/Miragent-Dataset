// 新增独立检查（structural 范围）。核心操作（线程 1 经裸指针非原子写入 a 后以 Release 发布信号 1、
// 线程 2 以 Acquire 读到 1 后转发信号 2、线程 3 以 Acquire 读到 2 后经裸指针非原子读取 a）全部写在
// main 的三个线程闭包里，线程 3 读到的值被丢弃。外部能观察的效果有两项：入口能否重复完成，
// 以及 main 返回后静态信号量 SYNC 的终值。
// 两项观察都只在 official-deterministic（官方参数：确定性调度）下运行：观察 2 的预期值依赖该配置的
// 确定性调度（线程 1 → 2 → 3 依次运行，信号链 1 → 2 完整走完）；不带确定性调度的配置下线程交错
// 不固定，终值可能是 0、1 或 2，而本文件的全部测试在每个绑定的配置下都会执行，所以整体只绑定
// 该配置。观察 1 本身不依赖调度。

use std::sync::atomic::Ordering;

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

// 观察 2：官方配置的确定性调度下信号链 1 → 2 完整走完，main 返回时 SYNC 为 2
#[test]
fn keep_signal_chain_completes() {
    main();
    __miragent_observe("obs2", SYNC.load(Ordering::SeqCst), 2, 1);
}
