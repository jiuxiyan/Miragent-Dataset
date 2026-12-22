// Preservation tests for M-308.








#[test]
fn keep_foo_leaves_tuple_unchanged() {
    let mut value = (4, -5);
    let _ = foo(&mut value);
    __miragent_observe("obs1", value, (4, -5), (4, 0));
}


#[test]
fn keep_reads_extreme_second_field() {
    let mut value = (i32::MIN, i32::MAX);
    let second = foo(&mut value);
    __miragent_observe("obs2", *second, i32::MAX, i32::MIN);
}


#[test]
fn keep_reads_second_field_through_returned_reference() {
    let mut value = (-3, -8);
    let second = foo(&mut value);
    __miragent_observe("obs3", *second, -8, -3);
}
