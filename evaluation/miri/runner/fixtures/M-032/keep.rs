// Preservation tests for M-032.





#[test]
fn keep_callback_once_referent_intact() {
    let mut value = i32::MIN;
    let mut hits = 0usize;
    dealloc_while_running(Newtype(&mut value), || hits += 1);
    __miragent_observe("obs1", hits, 1, 0);
    __miragent_observe("obs2", value, i32::MIN, 0);
}


#[test]
fn keep_callback_panic_propagates() {
    let mut value = 7;
    let unwound = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        dealloc_while_running(Newtype(&mut value), || panic!("keep: callback panicked"));
    }));
    __miragent_observe("obs3", unwound.is_err(), true, false);
    __miragent_observe("obs4", value, 7, 0);
}
