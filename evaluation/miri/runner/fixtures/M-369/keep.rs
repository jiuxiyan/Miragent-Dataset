// Preservation tests for M-369.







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
fn keep_f_returns_valid_nonzero() {
    let is_nonzero = f().get() != 0;
    __miragent_observe("obs2", is_nonzero, true, false);
}
