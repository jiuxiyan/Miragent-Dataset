// Preservation tests for M-387.









use std::sync::atomic::{AtomicU8, Ordering};

static LAST_CALLED: AtomicU8 = AtomicU8::new(0);

fn keep_first() {
    LAST_CALLED.store(1, Ordering::SeqCst);
}

fn keep_second() {
    LAST_CALLED.store(2, Ordering::SeqCst);
}


#[test]
fn keep_a_round_trip_first() {
    let u = MyUninit { uninit: [keep_first] };
    let read = unsafe { u.uninit };
    let f = read[0];
    f();
    let called = LAST_CALLED.load(Ordering::SeqCst);
    __miragent_observe("obs1", called, 1, 2);
}


#[test]
fn keep_b_round_trip_second() {
    let u = MyUninit { uninit: [keep_second] };
    let read = unsafe { u.uninit };
    let f = read[0];
    f();
    let called = LAST_CALLED.load(Ordering::SeqCst);
    __miragent_observe("obs2", called, 2, 1);
}


#[test]
fn keep_c_layout() {
    let layout = (std::mem::size_of::<MyUninit>(), std::mem::align_of::<MyUninit>());
    __miragent_observe("obs3", layout, (8, 8), (8, 1));
}
