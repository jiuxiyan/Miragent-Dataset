// Preservation tests for M-014.





#[test]
fn keep_cell_set_and_x_preserved() {
    let x = -3;
    let mut y = std::cell::Cell::new(4);
    safe(&x, &mut y);
    __miragent_observe("obs1", (x, y.get()), (-3, 1), (-3, 4));
}


#[test]
fn keep_repeated_call_sets_cell_again() {
    let x = 0;
    let mut y = std::cell::Cell::new(i32::MIN);
    safe(&x, &mut y);
    y.set(5);
    safe(&x, &mut y);
    __miragent_observe("obs2", (x, y.get()), (0, 1), (0, 5));
}


#[test]
fn keep_static_target_with_equal_initial_value() {
    static X: i32 = 6;
    let mut y = std::cell::Cell::new(X);
    safe(&X, &mut y);
    __miragent_observe("obs3", (X, y.get()), (6, 1), (6, 6));
}
