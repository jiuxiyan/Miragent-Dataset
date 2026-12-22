// Preservation tests for M-298.






#[test]
fn keep_a_lower_boundary_preserved() {
    let mut low = i32::MIN;
    <i32 as Bad>::do_bad(&mut low);
    __miragent_observe("obs1", low, i32::MIN, 0);
}


#[test]
fn keep_b_upper_boundary_preserved() {
    let mut high = i32::MAX;
    high.do_bad();
    __miragent_observe("obs2", high, i32::MAX, 0);
}


#[test]
fn keep_c_dyn_dispatch_preserves_value() {
    let mut value = -12345;
    let receiver: &mut dyn Bad = &mut value;
    receiver.do_bad();
    __miragent_observe("obs3", value, -12345, -12344);
}
