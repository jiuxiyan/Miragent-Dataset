// Preservation tests for M-310.




use std::sync::atomic::{AtomicUsize, Ordering};


static A_ADDR: AtomicUsize = AtomicUsize::new(0);
static A_CALLS: AtomicUsize = AtomicUsize::new(0);
static A_SAME: AtomicUsize = AtomicUsize::new(0);

fn a_counting(raw: *mut i32) {
    A_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (raw as usize) == A_ADDR.load(Ordering::SeqCst);
    A_SAME.fetch_add(usize::from(same), Ordering::SeqCst);
}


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


static B_WANT: AtomicUsize = AtomicUsize::new(0);
static B_CALLS: AtomicUsize = AtomicUsize::new(0);
static B_HITS: AtomicUsize = AtomicUsize::new(0);

fn b_matching(raw: *mut i32) {
    B_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (raw as usize) == B_WANT.load(Ordering::SeqCst);
    B_HITS.fetch_add(usize::from(same), Ordering::SeqCst);
}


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


#[test]
fn keep_c_heap_slot_outlives_callback() {
    let mut slot = Box::new(5);
    inner(&mut slot, c_keep);
    *slot += 1;
    __miragent_observe("obs3", *slot, 6, 1);
}
