// Preservation tests for M-225.






#[test]
fn keep_discriminant_layout() {
    __miragent_observe("obs1", std::mem::size_of::<Exhaustive>(), 2, 1);
    __miragent_observe("obs2", std::mem::size_of::<NonExhaustive>(), 2, 1);
}


#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 8, 7);
}
