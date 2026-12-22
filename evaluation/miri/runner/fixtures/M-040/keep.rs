// Preservation tests for M-040.






#[test]
fn keep_a_returned_reference_aliases_second_field() {
    let mut value = (6, -8);
    let field = std::ptr::addr_of!(value.1);
    let (r,) = foo(&mut value);
    let same_location = std::ptr::eq(r, field);
    __miragent_observe("obs1", same_location, true, false);
    __miragent_observe("obs2", *r, -8, 6);
    __miragent_observe("obs3", value, (6, -8), (42, 23));
}


#[test]
fn keep_b_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs4", completed, 8, 7);
}
