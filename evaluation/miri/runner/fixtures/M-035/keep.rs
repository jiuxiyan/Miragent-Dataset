// Preservation tests for M-035.






#[test]
fn keep_a_none_is_accepted() {
    let accepted = std::panic::catch_unwind(|| foo(None)).is_ok();
    __miragent_observe("obs1", accepted, true, false);
}


#[test]
fn keep_b_some_referent_unchanged() {
    let value = -73;
    let shared = &value;
    foo(Some(shared));
    __miragent_observe("obs2", value, -73, 0);
    __miragent_observe("obs3", *shared, -73, 0);
}


#[test]
fn keep_c_referent_inside_array() {
    let data = [5, -73, 9];
    foo(Some(&data[1]));
    foo(None);
    __miragent_observe("obs4", data, [5, -73, 9], [5, 0, 9]);
}
