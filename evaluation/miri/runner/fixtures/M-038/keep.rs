// Preservation tests for M-038.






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
fn keep_b_reads_field_one_of_input() {
    let mut value = (5, -3);
    let r = foo(&mut value);
    __miragent_observe("obs2", *r, -3, 5);
}



#[test]
fn keep_c_aliases_field_and_preserves_tuple() {
    let mut value = (5, -3);
    let field = std::ptr::addr_of!(value.1);
    let r = foo(&mut value);
    __miragent_observe("obs3", std::ptr::eq(r, field), true, false);
    __miragent_observe("obs4", value, (5, -3), (42, -3));
}
