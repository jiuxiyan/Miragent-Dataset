// 新增独立检查（M-437）。只用 static_uninit_atomic 返回的同一个引用：先 store 再 load。
// 原版返回的引用指向未初始化的内存，经同一个引用先写入再读取也有定义（写入后字节即被初始化），
// 所以这两项观察在原版与参考上可以双端运行。读取线程读到的值在线程内被丢弃，
// relaxed 与 main 的数值结果不可观察，这里不对它们做数值观察。观察都在单线程内先后执行，不依赖线程调度。

// 观察 1：经同一个引用先 store 再 load，随后覆盖写入
#[test]
fn keep_a_store_then_load_through_one_reference() {
    let x = static_uninit_atomic();
    x.store(1, std::sync::atomic::Ordering::Relaxed);
    let first = x.load(std::sync::atomic::Ordering::Relaxed);
    x.store(0, std::sync::atomic::Ordering::Relaxed);
    let second = x.load(std::sync::atomic::Ordering::Relaxed);
    __miragent_observe("obs1", (first, second), (1, 0), (1, 1));
}

// 观察 2：usize 取值范围上界附近的值与最小正整数都能原样读回
#[test]
fn keep_b_range_bounds_round_trip() {
    let x = static_uninit_atomic();
    x.store(0xFFFF_FFFFusize, std::sync::atomic::Ordering::Relaxed);
    let high = x.load(std::sync::atomic::Ordering::Relaxed);
    x.store(1, std::sync::atomic::Ordering::Relaxed);
    let low = x.load(std::sync::atomic::Ordering::Relaxed);
    __miragent_observe("obs2", (high, low), (0xFFFF_FFFFusize, 1), (0xFFFF_FFFEusize, 1));
}
