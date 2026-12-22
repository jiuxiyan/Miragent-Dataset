// Preservation tests for M-016.






#[test]
fn keep_box_reused_for_second_call() {
    let (first_y, second_y) = (17, 23);
    let raw = Box::into_raw(Box::new(0));
    let first = unsafe { test(Box::from_raw(raw), &first_y) };
    let second = unsafe { test(Box::from_raw(raw), &second_y) };
    drop(unsafe { Box::from_raw(raw) });
    __miragent_observe("obs1", (first, second), (17, 23), (17, 5));
}


#[test]
fn keep_distinct_box_and_y() {
    let mut y = 17;
    let ptr = &mut y as *const i32;
    let raw = Box::into_raw(Box::new(0));
    let got = unsafe { test(Box::from_raw(raw), ptr) };
    let stored = unsafe { *raw };
    drop(unsafe { Box::from_raw(raw) });
    __miragent_observe("obs2", got, 17, 5);
    __miragent_observe("obs3", stored, 5, 0);
    __miragent_observe("obs4", y, 17, 5);
}


#[test]
fn keep_extreme_y_values() {
    let (max, minus_one) = (i32::MAX, -1);
    let first_raw = Box::into_raw(Box::new(-7));
    let got_max = unsafe { test(Box::from_raw(first_raw), &max) };
    let second_raw = Box::into_raw(Box::new(3));
    let got_minus_one = unsafe { test(Box::from_raw(second_raw), &minus_one) };
    drop(unsafe { Box::from_raw(first_raw) });
    drop(unsafe { Box::from_raw(second_raw) });
    __miragent_observe("obs5", (got_max, got_minus_one), (2147483647, -1), (2147483647, 0));
}
