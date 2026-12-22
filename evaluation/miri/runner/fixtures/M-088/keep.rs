// Preservation tests for M-088.







use std::sync::atomic::{AtomicU16, Ordering};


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


#[test]
fn keep_stores_reach_the_atomic() {
    let a = AtomicU16::new(0x1234);
    let r = convert(&a);
    r[0].store(0x30, Ordering::SeqCst);
    __miragent_observe("obs2", a.load(Ordering::SeqCst), 4656, 12340);
    r[1].store(0x40, Ordering::SeqCst);
    __miragent_observe("obs3", a.load(Ordering::SeqCst), 16432, 12352);
}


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
