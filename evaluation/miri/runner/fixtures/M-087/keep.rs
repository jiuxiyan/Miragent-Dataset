// Preservation tests for M-087.







use std::sync::atomic::{AtomicU16, Ordering};


#[test]
fn keep_bytes_in_memory_order() {
    let a = AtomicU16::new(0x0102);
    let r = convert(&a);
    __miragent_observe(
        "obs1",
        (
            r[0].load(Ordering::SeqCst),
            r[1].load(Ordering::SeqCst),
            a.load(Ordering::SeqCst),
        ),
        (2, 1, 258),
        (1, 2, 258),
    );
}


#[test]
fn keep_stores_reach_the_atomic() {
    let a = AtomicU16::new(0x0102);
    let r = convert(&a);
    r[0].store(0x30, Ordering::SeqCst);
    __miragent_observe("obs2", a.load(Ordering::SeqCst), 304, 770);
    r[1].store(0x40, Ordering::SeqCst);
    __miragent_observe("obs3", a.load(Ordering::SeqCst), 16432, 12352);
}


#[test]
fn keep_value_boundaries() {
    let a = AtomicU16::new(u16::MAX);
    let r = convert(&a);
    __miragent_observe(
        "obs4",
        (
            r[0].load(Ordering::SeqCst),
            r[1].load(Ordering::SeqCst),
            a.load(Ordering::SeqCst),
        ),
        (255, 255, 65535),
        (255, 254, 65535),
    );
}
