// Preservation tests for M-222.






#[test]
fn keep_e_layout_is_c_int_sized() {
    __miragent_observe("obs1", std::mem::size_of::<E>(), 4, 0);
    __miragent_observe("obs2", std::mem::align_of::<E>(), 4, 1);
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
