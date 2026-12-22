// Preservation tests for M-107.






#[test]
fn keep_distinct_target_is_overwritten() {
    let mut target = S(7);
    callee(S(42), &mut target);
    __miragent_observe("obs1", target.0, 0, 7);
}


#[test]
fn keep_middle_element_only_is_overwritten() {
    let mut cells = [S(5), S(6), S(7)];
    callee(S(42), &mut cells[1]);
    __miragent_observe("obs2", (cells[0].0, cells[1].0, cells[2].0), (5, 0, 7), (0, 6, 7));
}


#[test]
fn keep_non_witness_argument_still_stores() {
    let mut target = S(5);
    let _panicked = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| callee(S(1), &mut target)));
    __miragent_observe("obs3", target.0, 0, 5);
}
