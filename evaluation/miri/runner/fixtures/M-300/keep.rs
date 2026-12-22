// Preservation tests for M-300.








#[test]
fn keep_a_long_backing_arrays() {
    let mut x = [7u8, 8, 9, 10, 11, 12];
    let mut y = [1u8, 2, 3, 4, 5, 6];
    unsafe { stuff(&mut x[0], y.as_mut_ptr()) };
    __miragent_observe("obs1", x, [7, 8, 9, 10, 11, 12], [7, 8, 9, 42, 11, 12]);
    __miragent_observe("obs2", y, [1, 42, 3, 42, 5, 6], [1, 42, 42, 42, 5, 6]);
}


#[test]
fn keep_b_x_inside_longer_allocation() {
    let mut buf = [5u8, 6, 7, 8, 9, 10, 11];
    let mut y = [0u8; 4];
    unsafe { stuff(&mut buf[2], y.as_mut_ptr()) };
    __miragent_observe("obs3", buf, [5, 6, 7, 8, 9, 10, 11], [5, 6, 7, 8, 9, 42, 11]);
    __miragent_observe("obs4", y, [0, 42, 0, 42], [0, 42, 0, 0]);
}


#[test]
fn keep_c_repeated_calls_stable() {
    let mut x = [3u8, 3, 3, 3, 3];
    let mut y = [9u8; 5];
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| unsafe {
            stuff(&mut x[0], y.as_mut_ptr())
        }))
        .is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs5", completed, 8, 7);
    __miragent_observe("obs6", y, [9, 42, 9, 42, 9], [9, 42, 42, 42, 9]);
}
