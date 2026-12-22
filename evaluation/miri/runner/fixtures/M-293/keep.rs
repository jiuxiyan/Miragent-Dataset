// Preservation tests for M-293.






#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}





#[test]
fn keep_tail_call_preserves_pointee() {
    let slot = std::cell::Cell::new(7_i32);
    f(slot.as_ptr());
    __miragent_observe("obs2", slot.get(), 7, 0);
}
