// Preservation tests for M-311.








#[test]
fn keep_a_store_with_zero_other() {
    let (mut m, other) = (5u8, 0u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs1", (m, other), (42, 0), (5, 0));
}


#[test]
fn keep_b_target_already_stored_other_max() {
    let (mut m, other) = (42u8, 255u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs2", (m, other), (42, 255), (255, 255));
}


#[test]
fn keep_c_other_equals_stored_value() {
    let (mut m, other) = (7u8, 42u8);
    write_to_mut(&mut m, &other);
    __miragent_observe("obs3", (m, other), (42, 42), (43, 42));
}
