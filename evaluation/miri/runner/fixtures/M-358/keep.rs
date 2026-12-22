// Preservation tests for M-358.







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
fn keep_pair_field_offsets() {
    __miragent_observe(
        "obs2",
        [std::mem::offset_of!(Pair, 0), std::mem::offset_of!(Pair, 1)],
        [0, 2],
        [2, 0],
    );
}
