// Preservation tests for M-224.







#[test]
fn keep_both_enums_are_repr_u8_sized() {
    __miragent_observe("obs1", (std::mem::size_of::<Exhaustive>(), std::mem::size_of::<NonExhaustive>()), (2, 2), (4, 4));
    __miragent_observe("obs2", (std::mem::align_of::<Exhaustive>(), std::mem::align_of::<NonExhaustive>()), (1, 1), (2, 2));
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
