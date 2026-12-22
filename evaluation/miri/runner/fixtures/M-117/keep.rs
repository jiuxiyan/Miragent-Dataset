// Preservation tests for M-117.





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
fn keep_types_are_aligned_single_word_wrappers() {
    __miragent_observe(
        "obs2",
        (
            std::mem::size_of::<S1>(),
            std::mem::align_of::<S1>(),
            std::mem::size_of::<S2>(),
            std::mem::align_of::<S2>(),
        ),
        (4, 4, 4, 4),
        (4, 1, 4, 4),
    );
}
