// Preservation tests for M-406.





#[test]
fn keep_a_store_then_load_through_one_reference() {
    let x = static_uninit_atomic();
    x.store(1, std::sync::atomic::Ordering::Relaxed);
    let first = x.load(std::sync::atomic::Ordering::Relaxed);
    x.store(0, std::sync::atomic::Ordering::Relaxed);
    let second = x.load(std::sync::atomic::Ordering::Relaxed);
    __miragent_observe("obs1", (first, second), (1, 0), (1, 1));
}


#[test]
fn keep_b_range_bounds_round_trip() {
    let x = static_uninit_atomic();
    x.store(0xFFFF_FFFFusize, std::sync::atomic::Ordering::Relaxed);
    let high = x.load(std::sync::atomic::Ordering::Relaxed);
    x.store(1, std::sync::atomic::Ordering::Relaxed);
    let low = x.load(std::sync::atomic::Ordering::Relaxed);
    __miragent_observe("obs2", (high, low), (0xFFFF_FFFFusize, 1), (0xFFFF_FFFEusize, 1));
}
