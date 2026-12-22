// Preservation tests for M-282.







#[test]
fn keep_a_pointee_and_neighbours_unchanged() {
    let mut data = [3i32, -4, 5];
    callee(&mut data[1]);
    __miragent_observe("obs1", data, [3, -4, 5], [3, 0, 5]);
}


#[test]
fn keep_b_each_read_completes() {
    let mut completed = 0;
    for initial in [i32::MIN, -7, 0, 1, 16, i32::MAX] {
        let mut x = initial;
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| callee(&mut x))).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 6, 5);
}


#[test]
fn keep_c_wide_values_unchanged() {
    let mut data = [1000i32, -300, 127, 128];
    for slot in data.iter_mut() {
        callee(slot);
    }
    __miragent_observe("obs3", data, [1000, -300, 127, 128], [-24, -44, 127, -128]);
}


#[test]
fn keep_d_repeated_reads_across_elements() {
    let mut data = [11i32, -22, 33];
    for round in 0..24 {
        let slot = &mut data[round % 3];
        callee(slot);
    }
    __miragent_observe("obs4", data, [11, -22, 33], [11, 0, 33]);
}
