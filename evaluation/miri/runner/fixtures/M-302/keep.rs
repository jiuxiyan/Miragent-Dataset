// Preservation tests for M-302.







#[test]
fn keep_a_store_lands_in_callers_storage() {
    let mut data = [3i32, -4, 5];
    foo(&mut data[1]);
    __miragent_observe("obs1", data, [3, 31, 5], [3, 0, 5]);
}


#[test]
fn keep_b_store_overwrites_earlier_write() {
    let x = &mut 42;
    let xref = &mut *x;
    *xref = 18;
    foo(xref);
    __miragent_observe("obs2", *x, 31, 18);
}


#[test]
fn keep_c_repeated_calls_across_elements() {
    let mut data = [11i32, -22, 33];
    for round in 0..24 {
        let slot = &mut data[round % 3];
        foo(slot);
    }
    __miragent_observe("obs3", data, [31, 31, 31], [31, 31, 33]);
}
