// 新增独立普通行为检查（M-097，direct 范围）。保持项直接调用候选自己的 convert，
// 观察它返回的 [AtomicU8; 2] 视图：视图应与入参 AtomicU16 共用同一段 2 字节存储，
// 元素 i 对应该存储的第 i 个内存字节（评测宿主为小端，元素 0 是最低有效字节）。
// 这些测试只做单线程访问，不出现并发混合大小访问；原版的 convert 与修复后相同，
// 在这些输入上有定义，因此同一份测试在原版与参考上各跑一次作正对照。
// 不依赖候选的 use 项：标准库路径在模块内显式引入。
// 观察按测试名排序后的执行顺序登记：obs1、obs2、obs3、obs4。

use std::sync::atomic::{AtomicU16, Ordering};

// 观察 1：视图的两个字节与原值的内存字节序一致，读取不改变原值
#[test]
fn keep_bytes_in_memory_order() {
    let a = AtomicU16::new(0x1234);
    let r = convert(&a);
    __miragent_observe(
        "obs1",
        (
            r[0].load(Ordering::SeqCst),
            r[1].load(Ordering::SeqCst),
            a.load(Ordering::SeqCst),
        ),
        (52, 18, 4660),
        (18, 52, 4660),
    );
}

// 观察 2、3：经视图写入的值落到 AtomicU16 的对应字节
#[test]
fn keep_stores_reach_the_atomic() {
    let a = AtomicU16::new(0x1234);
    let r = convert(&a);
    r[0].store(0x30, Ordering::SeqCst);
    __miragent_observe("obs2", a.load(Ordering::SeqCst), 4656, 12340);
    r[1].store(0x40, Ordering::SeqCst);
    __miragent_observe("obs3", a.load(Ordering::SeqCst), 16432, 12352);
}

// 观察 4：边界值 0xFF00 的两个字节，以及读取之后原值不变
#[test]
fn keep_value_boundaries() {
    let a = AtomicU16::new(0xFF00);
    let r = convert(&a);
    __miragent_observe(
        "obs4",
        (
            r[0].load(Ordering::SeqCst),
            r[1].load(Ordering::SeqCst),
            a.load(Ordering::SeqCst),
        ),
        (0, 255, 65280),
        (0, 254, 65280),
    );
}
