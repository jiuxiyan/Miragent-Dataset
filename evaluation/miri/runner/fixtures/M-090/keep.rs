// Preservation tests for M-090.







use std::sync::atomic::{AtomicU16, Ordering};


#[test]
fn keep_bytes_in_memory_order() {
    let a = AtomicU16::new(0x305A);
    let r = convert(&a);
    __miragent_observe(
        "obs1",
        (
            r[0].load(Ordering::SeqCst),
            r[1].load(Ordering::SeqCst),
            a.load(Ordering::SeqCst),
        ),
        (90, 48, 12378),
        (48, 90, 12378),
    );
}


#[test]
fn keep_stores_reach_the_atomic() {
    let a = AtomicU16::new(0x305A);
    let r = convert(&a);
    r[0].store(0x11, Ordering::SeqCst);
    __miragent_observe("obs2", a.load(Ordering::SeqCst), 12305, 4442);
    r[1].store(0x22, Ordering::SeqCst);
    __miragent_observe("obs3", a.load(Ordering::SeqCst), 8721, 4386);
}


#[test]
fn keep_value_boundaries() {
    let a = AtomicU16::new(0);
    let r = convert(&a);
    a.store(0xFF00, Ordering::SeqCst);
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
