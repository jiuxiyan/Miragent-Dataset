// Preservation tests for M-034.





#[test]
fn keep_a_borrow_usable_for_smallest_positive() {
    let x = 1;
    let r = &x;
    foo(r);
    __miragent_observe("obs1", (*r, x), (1, 1), (0, 0));
}


#[test]
fn keep_b_entry_value_and_neighbors() {
    let values = [41, 42, 43];
    for v in &values {
        foo(v);
    }
    __miragent_observe("obs2", values, [41, 42, 43], [41, 0, 43]);
}


#[test]
fn keep_c_boundary_values() {
    let values = [i32::MIN, 0, i32::MAX];
    let mut completed = 0;
    for v in &values {
        foo(v);
        completed += 1;
    }
    __miragent_observe(
        "obs3",
        (values, completed),
        ([i32::MIN, 0, i32::MAX], 3),
        ([i32::MIN, 0, i32::MAX], 2),
    );
}
