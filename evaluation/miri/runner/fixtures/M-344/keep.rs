// Preservation tests for M-344.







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
fn keep_much_align_layout() {
    __miragent_observe(
        "obs2",
        (std::mem::align_of::<MuchAlign>(), std::mem::size_of::<MuchAlign>()),
        (256, 0),
        (1, 0),
    );
}
