// Preservation tests for M-229.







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
fn keep_human_layout() {
    let layout = (std::mem::size_of::<Human>(), std::mem::align_of::<Human>());
    __miragent_observe("obs2", layout, (0, 1), (0, 8));
}
