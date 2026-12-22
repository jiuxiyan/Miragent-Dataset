// Preservation tests for M-359.








#[test]
fn keep_c_layout() {
    __miragent_observe("obs1", std::mem::size_of::<U>(), 4, 3);
    __miragent_observe("obs2", std::mem::align_of::<U>(), 2, 1);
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
