// Preservation tests for M-012.





#[test]
fn keep_a_adjacent_places_in_one_allocation() {
    let mut pair = (11, 22);
    safe(&pair.0, &mut pair.1);
    __miragent_observe("obs1", pair, (11, 2), (2, 22));
}


#[test]
fn keep_b_write_replaces_old_value() {
    let x = -3;
    let mut y = 7;
    safe(&x, &mut y);
    __miragent_observe("obs2", (x, y), (-3, 2), (-3, 9));
}


#[test]
fn keep_c_extreme_old_value() {
    let mut y = i32::MAX;
    safe(&i32::MIN, &mut y);
    __miragent_observe("obs3", y, 2, 2147483647);
}
