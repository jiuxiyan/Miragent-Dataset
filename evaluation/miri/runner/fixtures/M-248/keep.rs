// Preservation tests for M-248.


use std::sync::atomic::{AtomicUsize, Ordering};


static A_ADDR: AtomicUsize = AtomicUsize::new(0);
static A_CALLS: AtomicUsize = AtomicUsize::new(0);
static A_SAME: AtomicUsize = AtomicUsize::new(0);

fn a_counting(x: &mut i32) {
    A_CALLS.fetch_add(1, Ordering::SeqCst);
    let same = (x as *mut i32 as usize) == A_ADDR.load(Ordering::SeqCst);
    A_SAME.fetch_add(usize::from(same), Ordering::SeqCst);
    *x += 3;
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
        (1, 1, 13),
        (1, 0, 13),
    );
}

fn b_double(x: &mut i32) {
    *x = x.wrapping_mul(2);
}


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


#[test]
fn keep_c_heap_slot_outlives_callback() {
    let mut slot = Box::new(5);
    inner(&mut slot, c_keep);
    *slot += 1;
    __miragent_observe("obs3", *slot, 6, 1);
}
