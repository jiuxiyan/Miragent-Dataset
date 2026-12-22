// Preservation tests for M-343.








#[test]
fn keep_declared_layout_of_partial_drop() {
    __miragent_observe(
        "obs1",
        (
            std::mem::align_of::<PartialDrop>(),
            std::mem::size_of::<PartialDrop>(),
            std::mem::offset_of!(PartialDrop, a),
            std::mem::offset_of!(PartialDrop, b),
        ),
        (2, 2, 0, 1),
        (1, 2, 0, 1),
    );
}




#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 8, 7);
}
