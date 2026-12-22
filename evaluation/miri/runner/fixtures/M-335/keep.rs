// 新增独立普通行为检查（M-335）。三个测试都只调用保留接口 inner，并传入不释放所指内存的回调：
// 原版的 inner 在这类输入上有定义，所以原版与参考版可以运行同一份测试。
// 回调类型是 fn(*mut i32)，经裸指针写入需要 unsafe，保持项不写 unsafe：回调只记录调用次数，
// 并把收到的指针地址与调用方变量的地址作比较（只比较地址整数，不解引用、不恢复指针）。
// 观察顺序按测试名排序后的执行顺序登记：obs1、obs2、obs3。
use std::sync::atomic::{AtomicUsize, Ordering};

// 回调被调用的次数，以及它收到的指针是否指向调用方传入的那块存储。
static A_ADDR: AtomicUsize = AtomicUsize::new(0);
static A_CALLS: AtomicUsize = AtomicUsize::new(0);
static A_SAME: AtomicUsize = AtomicUsize::new(0);

fn a_counting(raw: *mut i32) {
    A_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (raw as usize) == A_ADDR.load(Ordering::SeqCst);
    A_SAME.fetch_add(usize::from(same), Ordering::SeqCst);
}

// 观察 1：回调恰好被调用一次，收到的是指向调用方存储的指针，inner 自身不改写它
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
        (1, 1, 10),
        (1, 0, 10),
    );
}

// 当次调用方存储的地址；回调每次把收到的地址与它比较。
static B_WANT: AtomicUsize = AtomicUsize::new(0);
static B_CALLS: AtomicUsize = AtomicUsize::new(0);
static B_HITS: AtomicUsize = AtomicUsize::new(0);

fn b_matching(raw: *mut i32) {
    B_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (raw as usize) == B_WANT.load(Ordering::SeqCst);
    B_HITS.fetch_add(usize::from(same), Ordering::SeqCst);
}

// 观察 2：连续三次调用各自拿到的是当次调用方的存储（不是某一块固定的或缓存的地址）
#[test]
fn keep_b_each_call_gets_its_own_slot() {
    let mut a = -1;
    let mut b = 0;
    let mut c = 42;
    B_CALLS.store(0, Ordering::SeqCst);
    B_HITS.store(0, Ordering::SeqCst);
    B_WANT.store(&a as *const i32 as usize, Ordering::SeqCst);
    inner(&mut a, b_matching);
    B_WANT.store(&b as *const i32 as usize, Ordering::SeqCst);
    inner(&mut b, b_matching);
    B_WANT.store(&c as *const i32 as usize, Ordering::SeqCst);
    inner(&mut c, b_matching);
    __miragent_observe(
        "obs2",
        (B_CALLS.load(Ordering::SeqCst), B_HITS.load(Ordering::SeqCst), [a, b, c]),
        (3, 3, [-1, 0, 42]),
        (3, 0, [-1, 0, 42]),
    );
}

fn c_keep(_: *mut i32) {}

// 观察 3：回调既不改写也不释放时，inner 返回后调用方仍能使用同一块堆存储，值保持不变
#[test]
fn keep_c_heap_slot_outlives_callback() {
    let mut slot = Box::new(5);
    inner(&mut slot, c_keep);
    *slot += 1;
    __miragent_observe("obs3", *slot, 6, 1);
}
