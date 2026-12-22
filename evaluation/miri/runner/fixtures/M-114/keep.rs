// Preservation tests for M-114.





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
fn keep_types_occupy_four_words() {
    __miragent_observe(
        "obs2",
        (std::mem::size_of::<S>(), std::mem::size_of::<A>()),
        (16, 16),
        (32, 16),
    );
}
