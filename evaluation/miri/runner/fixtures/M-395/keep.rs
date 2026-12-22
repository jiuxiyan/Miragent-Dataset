// Preservation tests for M-395.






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
fn keep_void_layout() {
    let layout = (std::mem::size_of::<Void>(), std::mem::align_of::<Void>());
    __miragent_observe("obs2", layout, (0, 1), (0, 2));
}
