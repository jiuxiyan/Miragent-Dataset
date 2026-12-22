// Preservation tests for M-039.







#[test]
fn keep_a_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 8, 7);
}


#[test]
fn keep_b_returned_reference_aliases_field() {
    let mut value = (4, 5);
    let field = &value.1 as *const i32;
    let ret = foo(&mut value);
    let same = std::ptr::eq(ret.unwrap(), field);
    __miragent_observe("obs2", same, true, false);
    let through = *ret.unwrap();
    __miragent_observe("obs3", through, 5, 4);
}
