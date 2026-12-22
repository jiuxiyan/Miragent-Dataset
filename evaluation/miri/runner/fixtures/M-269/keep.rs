// Preservation tests for M-269.




#[test]
fn keep_a_leaves_both_values_untouched() {
    let mut x = 3;
    let mut y = -4;
    inner(&mut x, &mut y);
    let first = (x, y);
    let mut x = i32::MIN;
    let mut y = 1;
    inner(&mut x, &mut y);
    let second = (x, y);
    let mut x = 127;
    let mut y = -128;
    inner(&mut x, &mut y);
    let third = (x, y);
    __miragent_observe(
        "obs1",
        (first, second, third),
        ((3, -4), (i32::MIN, 1), (127, -128)),
        ((-4, -4), (1, 1), (-128, -128)),
    );
}


#[test]
fn keep_b_array_element_is_untouched() {
    let mut buf = [10, 20, 30];
    let mut y = 40;
    let (_, tail) = buf.split_at_mut(1);
    inner(tail.as_mut_ptr(), &mut y);
    __miragent_observe("obs2", (buf, y), ([10, 20, 30], 40), ([10, 0, 30], 40));
}


#[test]
fn keep_c_equal_values_at_distinct_locations() {
    let mut x = 5;
    let mut y = 5;
    inner(&mut x, &mut y);
    __miragent_observe("obs3", (x, y), (5, 5), (5, 0));
}
