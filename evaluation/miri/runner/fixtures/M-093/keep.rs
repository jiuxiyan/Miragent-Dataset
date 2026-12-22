// 新增独立普通行为检查（M-093，direct 范围）。保持项直接调用候选自己的 spawn_thread 与 finish，
// 走一遍完整协议：先把 P 复位为 null，再启动工作线程，最后把地址交给 finish 发布、join 并读回。
// 目标存储在调用 spawn_thread 之前就已存在，读回发生在 join 之后，所以这些输入对原版有定义，
// 同一份测试在原版与参考上各跑一次作正对照。这里不调用 main（原版的 main 含数据竞争）。
// 不依赖候选的 use 项：标准库路径在模块内显式引入。
// 观察按测试名排序后的执行顺序登记：obs1（boundary）、obs2（middle）、obs3（rounds）。

use std::ptr::null_mut;
use std::sync::atomic::Ordering::Relaxed;

fn protocol(val_ptr: *mut u8) {
    P.store(null_mut(), Relaxed);
    let worker = spawn_thread();
    finish(worker, val_ptr);
}

// 观察 1：边界位置——两个数组各自的第一个与最后一个字节
#[test]
fn keep_boundary_bytes() {
    let mut head = [1, 2, 3];
    let mut tail = [4, 5, 6];
    protocol(std::ptr::addr_of_mut!(head[0]));
    protocol(std::ptr::addr_of_mut!(tail[2]));
    __miragent_observe(
        "obs1",
        (head, tail),
        ([127, 2, 3], [4, 5, 127]),
        ([1, 127, 3], [4, 127, 6]),
    );
}

// 观察 2：写入落在发布的地址上，同一数组里的相邻字节不变
#[test]
fn keep_middle_byte_with_neighbors() {
    let mut buf = [10, 20, 30, 40, 50];
    protocol(std::ptr::addr_of_mut!(buf[2]));
    __miragent_observe("obs2", buf, [10, 20, 127, 40, 50], [10, 127, 30, 40, 50]);
}

// 观察 3：同一个局部变量连续三轮以不同初值走协议，每轮都被写成 127
// （每轮重新取地址：经局部变量直接写入之后，之前取得的裸指针不能再使用）
#[test]
fn keep_rounds_on_same_storage() {
    let mut value = 0u8;
    let mut seen = [0u8; 3];
    for (slot, initial) in [127u8, 0, 42].into_iter().enumerate() {
        value = initial;
        let value_ptr = std::ptr::addr_of_mut!(value);
        protocol(value_ptr);
        seen[slot] = value;
    }
    __miragent_observe("obs3", seen, [127, 127, 127], [127, 0, 127]);
}
