// Preservation tests for M-109.




#[test]
fn keep_extreme_pointees_keep_own_values() {
    let mut low = S(i32::MIN);
    let mut high = S(i32::MAX);
    change_arg(S(i32::MAX), &mut low);
    change_arg(S(i32::MIN), &mut high);
    __miragent_observe("obs1", (low.0, high.0), (i32::MIN, i32::MAX), (0, 0));
}


#[test]
fn keep_moved_argument_leaves_pointee_alone() {
    let non_copy = S(42);
    let mut observed = S(7);
    let ptr: *mut S = std::ptr::addr_of_mut!(observed);
    change_arg(non_copy, ptr);
    __miragent_observe("obs2", observed.0, 7, 0);
}


#[test]
fn keep_read_only_pointer_is_only_read() {
    let observed = S(-3);
    let ptr = &observed as *const S as *mut S;
    change_arg(S(5), ptr);
    __miragent_observe("obs3", observed.0, -3, 0);
}
