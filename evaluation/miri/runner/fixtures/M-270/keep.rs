// 新增独立普通行为检查（M-270）。三个测试都只调用保留接口 inner，并传入不释放所指内存的回调：
// 原版的 inner 在这类输入上有定义，所以原版与参考版可以运行同一份测试。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
use std::sync::atomic::{AtomicUsize, Ordering};

// 回调被调用的次数，以及它收到的引用是否就是调用方传入的那块存储（只比较地址整数，不恢复指针）。
static A_ADDR: AtomicUsize = AtomicUsize::new(0);
static A_CALLS: AtomicUsize = AtomicUsize::new(0);
static A_SAME: AtomicUsize = AtomicUsize::new(0);

fn a_counting(x: &mut i32) {
    A_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (x as *mut i32 as usize) == A_ADDR.load(Ordering::SeqCst);
    A_SAME.fetch_add(usize::from(same), Ordering::SeqCst);
    *x += 3;
}

// 观察 1：回调恰好被调用一次，收到的是调用方的存储，写入对调用方可见
#[test]
fn keep_a_calls_back_once_on_callers_slot() {
    let mut x = 10;
    A_ADDR.store(&x as *const i32 as usize, Ordering::SeqCst);
    A_CALLS.store(0, Ordering::SeqCst);
    A_SAME.store(0, Ordering::SeqCst);
    inner(&mut x, a_counting);
    __miragent_observe(
        "obs1",
        (A_CALLS.load(Ordering::SeqCst), A_SAME.load(Ordering::SeqCst), x),
        (1, 1, 13),
        (1, 0, 13),
    );
}

fn b_double(x: &mut i32) {
    *x = x.wrapping_mul(2);
}

// 观察 2：回调的写入落在调用方的存储上（三个不同的初值）
#[test]
fn keep_b_mutation_is_visible_to_caller() {
    let mut a = -7;
    let mut b = 0;
    let mut c = 21;
    inner(&mut a, b_double);
    inner(&mut b, b_double);
    inner(&mut c, b_double);
    __miragent_observe("obs2", [a, b, c], [-14, 0, 42], [-7, 0, 21]);
}

fn c_keep(_: &mut i32) {}

// 观察 3：回调既不改写也不释放时，inner 返回后调用方仍能使用同一块堆存储，值保持不变
#[test]
fn keep_c_heap_slot_outlives_callback() {
    let mut slot = Box::new(5);
    inner(&mut slot, c_keep);
    *slot += 1;
    __miragent_observe("obs3", *slot, 6, 1);
}
