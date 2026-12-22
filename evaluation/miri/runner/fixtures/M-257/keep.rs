// Preservation tests for M-257.




#[test]
fn keep_entry_shape_value_unchanged() {
    let mut x = 15;
    callee(&mut x);
    __miragent_observe("obs1", x, 15, 0);
}


#[test]
fn keep_read_leaves_neighbor_elements_unchanged() {
    let mut data = [3, 4, 5, 6];
    callee(&mut data[1]);
    callee(&mut data[2]);
    __miragent_observe("obs2", data, [3, 4, 5, 6], [3, 0, 0, 6]);
}


#[test]
fn keep_repeated_reads_complete_without_change() {
    let mut x = 7;
    let mut completed = 0;
    for _ in 0..16 {
        completed += usize::from(
            std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                callee(&mut x);
            }))
            .is_ok(),
        );
    }
    __miragent_observe("obs3", (completed, x), (16, 7), (16, 0));
}
