// 新增独立检查（M-417，direct 范围）。只观察类型 MyUninit，不调用 main：
// 向 uninit 字段写入 [fn(); 1] 后读回该字段，调用读回的函数指针，核对执行的就是写入的那个函数（而不是另一个函数）；
// 以及联合体的大小与对齐。
// 写入与读回的都是有效值（已初始化的真实函数指针），原版与修复版的类型声明相同，
// 所以同一份保持项可以在原版与参考上各运行一次做双端正对照；
// main 的完成性由继承测试 repaired_entry_completes、initialized_pointer_calls 只在参考端与候选端检查。
// 函数指针之间不能用 == 比较（官方 -Dwarnings 下编译失败），这里按调用效果辨认读回的是哪个函数：
// 两个函数分别把本模块自己的计数器 LAST_CALLED 置为 1 与 2，不涉及候选的任何状态。
// 读回的值与布局只取决于联合体的声明，default-strict 下预期相同。

use std::sync::atomic::{AtomicU8, Ordering};

static LAST_CALLED: AtomicU8 = AtomicU8::new(0);

fn keep_first() {
    LAST_CALLED.store(1, Ordering::SeqCst);
}

fn keep_second() {
    LAST_CALLED.store(2, Ordering::SeqCst);
}

// 观察 1：写入 [keep_first] 后读回 uninit 字段并调用：执行的是 keep_first
#[test]
fn keep_a_round_trip_first() {
    let u = MyUninit { uninit: [keep_first] };
    let read = unsafe { u.uninit };
    let f = read[0];
    f();
    let called = LAST_CALLED.load(Ordering::SeqCst);
    __miragent_observe("obs1", called, 1, 2);
}

// 观察 2：写入 [keep_second] 后读回 uninit 字段并调用：执行的是 keep_second
#[test]
fn keep_b_round_trip_second() {
    let u = MyUninit { uninit: [keep_second] };
    let read = unsafe { u.uninit };
    let f = read[0];
    f();
    let called = LAST_CALLED.load(Ordering::SeqCst);
    __miragent_observe("obs2", called, 2, 1);
}

// 观察 3：MyUninit 的布局：大小为 8、对齐为 8
#[test]
fn keep_c_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs3", layout, (8, 8), (8, 1));
}
